from PyQt6.QtWidgets import QWidget, QVBoxLayout, QDialog, QPushButton, QHBoxLayout, QLabel, QApplication
from PyQt6.QtSvgWidgets import QSvgWidget
from PyQt6.QtCore import Qt, QPoint, pyqtSignal, QUrl, QRect
from PyQt6.QtGui import QPixmap, QPainter
import chess
import chess.svg

class PromotionDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Promote Pawn")
        self.selected_piece = None
        self.init_ui()

    def init_ui(self):
        layout = QHBoxLayout()
        self.setLayout(layout)
        
        pieces = [
            ("Queen", chess.QUEEN),
            ("Rook", chess.ROOK),
            ("Bishop", chess.BISHOP),
            ("Knight", chess.KNIGHT)
        ]
        
        for name, piece_type in pieces:
            btn = QPushButton(name)
            btn.clicked.connect(lambda checked, pt=piece_type: self.select_piece(pt))
            layout.addWidget(btn)

    def select_piece(self, piece_type):
        self.selected_piece = piece_type
        self.accept()

class ChessBoard(QWidget):
    # Signals to notify main window about moves
    move_made = pyqtSignal(chess.Move) 

    def apply_uci_move(self, uci_move):
        """
        Apply a move string (e.g. 'e2e4') from the engine.
        """
        try:
            move = chess.Move.from_uci(uci_move)
            if move in self.board.legal_moves:
                self.board.push(move)
                self.selected_square = None
                self.update_board()
                self.move_made.emit(move)
                # Sound removed per request
        except ValueError:
            print(f"Invalid UCI move: {uci_move}")

    def __init__(self):
        super().__init__()
        self.board = chess.Board()
        self.selected_square = None
        
        # Dragging state
        self.dragging_piece = None # The piece being dragged
        self.drag_origin = None    # Where drag started
        self.drag_label = None     # Visual label
        
        # View mode state
        self.is_view_mode = False

        self.init_ui()

    def init_ui(self):
        # We manually manage layout in resizeEvent
        self.svg_widget = QSvgWidget(self)
        self.update_board()

    def resizeEvent(self, event):
        # Force square aspect ratio
        size = min(self.width(), self.height())
        
        # Center coordinates
        x = (self.width() - size) // 2
        y = (self.height() - size) // 2
        
        self.svg_widget.setGeometry(x, y, size, size)
        
    def get_square_from_pos(self, pos):
        # Layout specific math
        size = min(self.width(), self.height())
        offset_x = (self.width() - size) // 2
        offset_y = (self.height() - size) // 2
        
        local_x = pos.x() - offset_x
        local_y = pos.y() - offset_y
        
        if local_x < 0 or local_x >= size or local_y < 0 or local_y >= size:
            return None

        # now local_x, local_y are in 0..size
        width = size
        height = size
        
        file_idx = int(local_x / (width / 8))
        rank_idx = 7 - int(local_y / (height / 8))
        if 0 <= file_idx <= 7 and 0 <= rank_idx <= 7:
            return chess.square(file_idx, rank_idx)
        return None

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            if self.is_view_mode:
                return # Disable interaction in view mode

            square = self.get_square_from_pos(event.pos())
            if square is None:
                # Clicked outside board area
                if self.selected_square is not None:
                     self.selected_square = None
                     self.update_board()
                return

            piece = self.board.piece_at(square)
            
            # Start Drag if piece belongs to current turn
            if piece and piece.color == self.board.turn:
                self.drag_origin = square
                self.dragging_piece = piece
                self.selected_square = square # Select it as well
                
                # Create visual drag label
                self.create_drag_label(piece, event.pos())
                
                self.update_board() # To show highlights
            else:
                # Move to empty/capture logic handled in release or click-click logic
                # But here we just set selection if we clicked opponent (illegal usually unless capture)
                # If we clicked empty square with selection -> handled in Release?
                # Actually if we define click-click as "Click 1, Release 1, Click 2, Release 2"
                # If we are here, we just pressed.
                pass

    def mouseMoveEvent(self, event):
        if self.drag_label:
            # Update label position to center on cursor
            d_width = self.drag_label.width()
            d_height = self.drag_label.height()
            
            new_pos = event.pos() - QPoint(int(d_width/2), int(d_height/2))
            self.drag_label.move(new_pos)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            if self.is_view_mode:
                return

            square = self.get_square_from_pos(event.pos())
            
            # If we were dragging
            if self.drag_label:
                self.drag_label.close()
                self.drag_label = None
                
                if square is not None and square != self.drag_origin:
                    # Attempt move
                    self.try_move(self.drag_origin, square)
                else:
                    # Dropped on same square or outside
                    pass
            
            else:
                # Click-click logic
                if self.selected_square is not None and square is not None and square != self.selected_square:
                     self.try_move(self.selected_square, square)

            self.dragging_piece = None
            self.drag_origin = None

    def create_drag_label(self, piece, pos):
        svg_data = chess.svg.piece(piece=piece).encode('utf-8')
        
        self.drag_label = QSvgWidget(self)
        self.drag_label.load(svg_data)
        
        # Resize relative to current board size
        size = min(self.width(), self.height())
        sq_size = size / 8
        self.drag_label.resize(int(sq_size), int(sq_size))
        
        new_pos = pos - QPoint(int(self.drag_label.width()/2), int(self.drag_label.height()/2))
        self.drag_label.move(new_pos)
        self.drag_label.show()
        self.drag_label.raise_()

    def try_move(self, from_square, to_square):
        move = chess.Move(from_square, to_square)
        
        # Promotion Check
        piece = self.board.piece_at(from_square)
        is_promotion = False
        if piece and piece.piece_type == chess.PAWN:
            if (piece.color == chess.WHITE and chess.square_rank(to_square) == 7) or \
               (piece.color == chess.BLACK and chess.square_rank(to_square) == 0):
                is_promotion = True

        if is_promotion:
            test_move = chess.Move(from_square, to_square, promotion=chess.QUEEN)
            if self.board.is_legal(test_move):
                dialog = PromotionDialog(self)
                if dialog.exec():
                    move.promotion = dialog.selected_piece
                else:
                    self.selected_square = None
                    self.update_board()
                    return
        
        if self.board.is_legal(move):
            self.board.push(move)
            self.selected_square = None
            self.update_board()
            self.move_made.emit(move) # Signal main window
            # Sound removed per request
        else:
            # illegal move
            dest_piece = self.board.piece_at(to_square)
            if dest_piece and dest_piece.color == self.board.turn:
                self.selected_square = to_square
                self.update_board()
            else:
                self.selected_square = None
                self.update_board()

    def update_board(self):
        fill = {}
        # Highlight Selected
        if self.selected_square is not None:
            fill[self.selected_square] = "#ccd233aa"
            
            # Highlight Legal Moves for selection
            for move in self.board.legal_moves:
                if move.from_square == self.selected_square:
                    fill[move.to_square] = "#aaffaa88" # Transparent green

        # Highlight Last Move
        if self.board.move_stack:
            last_move = self.board.peek()
            fill[last_move.from_square] = "#cdd26a" 
            fill[last_move.to_square] = "#aaa23a"

        # Highlight Check
        if self.board.is_check():
            king_square = self.board.king(self.board.turn)
            if king_square is not None:
                fill[king_square] = "#ff0000cc" # Red

        svg_bytes = chess.svg.board(
            self.board, 
            fill=fill,
            lastmove=self.board.peek() if self.board.move_stack else None
        ).encode('utf-8')
        
        self.svg_widget.load(svg_bytes)
