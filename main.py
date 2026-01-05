import sys
import random
import chess
from PyQt6.QtWidgets import QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QPushButton, QMessageBox, QInputDialog
from PyQt6.QtCore import Qt, QTimer
# Engine
from engine.loader import check_engine
from engine.worker import EngineWorker
from engine.analysis import AnalysisWorker
from engine.puzzles import load_puzzles, get_random_puzzle
# GUI
from gui.board import ChessBoard
from gui.history import HistoryPanel
from gui.eval_bar import EvalBar
from gui.analysis_report import AnalysisReport
from gui.setup_dialog import SetupDialog

class MainWindow(QMainWindow):
    def __init__(self, config):
        super().__init__()
        self.config = config
        self.setWindowTitle("Chess Application - " + config['mode'].title() + " Mode")
        self.resize(1200, 800)
        
        # State
        self.all_moves = []
        self.view_index = 0
        self.puzzle_solution = [] # List of UCI strings
        self.puzzle_fen = chess.STARTING_FEN
        self.current_puzzle_idx = 0
        
        # Initialize Engine
        self.engine_worker = EngineWorker()
        self.engine_worker.move_ready.connect(self.on_ai_move_ready)
        self.engine_worker.eval_updated.connect(self.on_eval_updated)
        self.engine_worker.start()
        
        self.init_ui()
        self.init_game()

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout()
        central_widget.setLayout(main_layout)
        
        # Eval Bar
        self.eval_bar = EvalBar()
        main_layout.addWidget(self.eval_bar)
        
        # Board
        self.board_widget = ChessBoard()
        self.board_widget.move_made.connect(self.on_move_made)
        main_layout.addWidget(self.board_widget, stretch=2)
        
        # Right Panel
        right_panel = QVBoxLayout()
        main_layout.addLayout(right_panel, stretch=1)
        
        self.history_panel = HistoryPanel()
        right_panel.addWidget(self.history_panel)
        
        # Navigation Controls
        controls_layout = QHBoxLayout()
        self.btn_start = QPushButton("<<")
        self.btn_back = QPushButton("<")
        self.btn_fwd = QPushButton(">")
        self.btn_end = QPushButton(">>")
        
        for btn in [self.btn_start, self.btn_back, self.btn_fwd, self.btn_end]:
            controls_layout.addWidget(btn)
            
        self.btn_start.clicked.connect(self.go_start)
        self.btn_back.clicked.connect(self.go_back)
        self.btn_fwd.clicked.connect(self.go_fwd)
        self.btn_end.clicked.connect(self.go_end)
        
        right_panel.addLayout(controls_layout)

    def init_game(self):
        # Clear State
        self.all_moves = []
        self.view_index = 0
        self.history_panel.reset()
        self.engine_worker.stop_thinking()
        
        mode = self.config['mode']
        
        if mode == "puzzle":
            puzzles = load_puzzles("assets/puzzles.csv")
            puzzle = get_random_puzzle(puzzles)
            if puzzle:
                self.puzzle_fen = puzzle['FEN']
                self.puzzle_solution = puzzle['Moves'].split(' ')
                self.current_puzzle_move_idx = 0
                
                self.board_widget.board.set_fen(self.puzzle_fen)
                self.board_widget.update_board()
                
                # Check if it's black to move in puzzle?
                # Usually puzzles are "White to move" or similar.
                # If black to move, user plays black?
                # We should set user color based on puzzle turn?
                # For now let's assume user plays the side to move.
                pass
            else:
                QMessageBox.warning(self, "Error", "No puzzles found in assets/puzzles.csv")
                self.config['mode'] = 'play' # Fallback
                self.init_game()
                return

        else:
            # Play Mode
            self.puzzle_fen = chess.STARTING_FEN
            self.board_widget.board.reset()
            self.board_widget.update_board()
            
            # Configure Rating
            elo = self.config['elo']
            self.engine_worker.configure_rating(elo)
            
            # Color & AI Move
            user_color = self.config['color']
            
            # Determine AI Color
            if user_color == 'white':
                self.ai_color = chess.BLACK
            elif user_color == 'black':
                self.ai_color = chess.WHITE
            else: # Random
                if random.choice([True, False]):
                    self.ai_color = chess.BLACK # User White
                else:
                    self.ai_color = chess.WHITE # User Black
            
            # If AI is White, AI moves first
            if self.ai_color == chess.WHITE:
                # Trigger AI
                QTimer.singleShot(1000, lambda: self.engine_worker.start_thinking(self.board_widget.board.fen()))

    def on_move_made(self, move):
        # 1. Handle Time Travel Truncation
        if self.view_index < len(self.all_moves):
            # Truncate future
            self.all_moves = self.all_moves[:self.view_index]
            # Must Rebuild History Panel
            self.rebuild_history_panel()
            
        # 2. Add Move
        self.all_moves.append(move)
        
        # SAN generation requires context (already on board)
        # Note: board_widget.try_move pushes first, checks len, calls us.
        # But we need to know if it was white or black for History
        # We can peek board.move_stack
        
        self.board_widget.board.pop()
        san = self.board_widget.board.san(move)
        is_white = self.board_widget.board.turn == chess.WHITE
        self.board_widget.board.push(move)
        
        self.history_panel.add_move(san, is_white)
        self.view_index = len(self.all_moves)
        
        # 3. Puzzle Mode Verification
        if self.config['mode'] == 'puzzle':
            expected_uci = self.puzzle_solution[self.current_puzzle_move_idx]
            
            # Check if user move matches expected (comparing UCI)
            if move.uci() == expected_uci:
                # Correct!
                self.current_puzzle_move_idx += 1
                
                # Check if puzzle finished
                if self.current_puzzle_move_idx >= len(self.puzzle_solution):
                    QMessageBox.information(self, "Success", "Puzzle Solved!")
                    # maybe load next?
                else:
                    # Opponent (Puzzle) Reply
                    reply_uci = self.puzzle_solution[self.current_puzzle_move_idx]
                    QTimer.singleShot(500, lambda: self.board_widget.apply_uci_move(reply_uci))
                    self.current_puzzle_move_idx += 1 # Advance for reply
            else:
                # Incorrect
                QMessageBox.warning(self, "Incorrect", "That is not the correct move.")
                # Undo move
                self.board_widget.board.pop() # Remove from board
                self.all_moves.pop() # Remove from list
                self.history_panel.table.setRowCount(self.history_panel.table.rowCount() - 1) # Simplistic undo visually? 
                # Calculating history undo is annoying. Rebuild is safer.
                self.rebuild_history_panel()
                self.view_index = len(self.all_moves)
                self.board_widget.update_board()
                return 

        # 4. Play Mode AI Response
        elif self.config['mode'] == 'play':
            if not self.board_widget.board.is_game_over():
                # Check if it's AI's turn
                # AI turn depends on user color choice from Init?
                # Actually, in 'play' mode, if Human moved, it's AI turn (unless self-play, but we assume Human vs AI)
                # We don't strictly enforce sides, but usually we want AI to reply.
                # If board.turn == BLACK, does AI play black?
                # We can deduce from config.
                
                turn = self.board_widget.board.turn
                # If config says user is white, AI plays black.
                # If user is black, AI plays white.
                
                user_color = self.config['color'] 
                # Ideally we stored actual determined color if it was random.
                # But let's just say "If it is AI's turn, think".
                # How do we know if it is AI turn?
                # We started AI if user=black.
                
                # Simple logic: If it's NOT user's turn (based on initial choice), AI plays.
                # However, if user chose "white", AI is black.
                # turn == black -> AI.
                
                # What if user chose "random"? We didn't store the result!
                # We should store `self.ai_color` in init.
                pass 
                
                # Let's rely on simple turn logic:
                # If the MOVE was made by BOARD widget user interaction, it's Human.
                # If the MOVE was applied via `apply_uci_move` (from AI), it's AI.
                # `on_move_made` is called for BOTH.
                # But we can check `self.sender()`?
                # Or just checking if it is now the AI's turn.
                
                # Problem: If AI moves, `on_move_made` is called. Logic flows here.
                # If we continually trigger AI, it plays vs itself.
                # We need to know who just moved.
                
                # Let's fix this by checking turn against `ai_color` (which we need).
                # But `init_game` didn't save `ai_color`.
                
                # Let's fix `self.ai_color` determination in move made logic below.
                
                if self.board_widget.board.turn == self.ai_color:
                     self.engine_worker.start_thinking(self.board_widget.board.fen())
            else:
                self.handle_game_over()

    def rebuild_history_panel(self):
        self.history_panel.reset()
        temp_board = chess.Board()
        if self.puzzle_fen:
            temp_board.set_fen(self.puzzle_fen)
        
        for m in self.all_moves:
            san = temp_board.san(m)
            is_white = temp_board.turn == chess.WHITE
            temp_board.push(m)
            self.history_panel.add_move(san, is_white)

    def on_ai_move_ready(self, uci_move):
        self.board_widget.apply_uci_move(uci_move)

    def on_eval_updated(self, relative_cp):
        # Flip relative CP if necessary
        turn = self.board_widget.board.turn
        if turn == chess.BLACK:
            abs_score = -relative_cp
        else:
            abs_score = relative_cp
        self.eval_bar.set_score(abs_score)

    def handle_game_over(self):
        reply = QMessageBox.question(self, "Game Over", "Game finished! Run analysis?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            self.start_analysis()

    def start_analysis(self):
        self.report_dialog = AnalysisReport(self)
        self.report_dialog.move_selected.connect(self.on_analysis_move_selected)
        self.report_dialog.show()
        self.analysis_worker = AnalysisWorker(self.all_moves)
        self.analysis_worker.progress_update.connect(self.report_dialog.update_progress)
        self.analysis_worker.analysis_complete.connect(self.report_dialog.show_results)
        self.analysis_worker.start()

    def on_analysis_move_selected(self, index):
        self.view_index = index + 1
        self.update_board_state()

    def update_board_state(self):
        # Reconstruct board state
        current_len = len(self.board_widget.board.move_stack)
        target_len = self.view_index
        
        # We can just reset and replay if we want to be safe with FENs
        # Especially with puzzles.
        # Differential approach is fine if we are on same root.
        # But if we are switching between puzzle and play? No, `init_game` resets.
        
        # If we are browsing history, differential is better for performance?
        # But `board.pop` works.
        
        if current_len > target_len:
            for _ in range(current_len - target_len):
                self.board_widget.board.pop()
        elif current_len < target_len:
            for i in range(current_len, target_len):
                move = self.all_moves[i]
                self.board_widget.board.push(move)
        
        self.board_widget.is_view_mode = (self.view_index < len(self.all_moves))
        self.board_widget.update_board()
        self.history_panel.highlight_move(self.view_index - 1)

    def go_start(self):
        self.view_index = 0
        self.update_board_state()

    def go_back(self):
        if self.view_index > 0:
            self.view_index -= 1
            self.update_board_state()

    def go_fwd(self):
        if self.view_index < len(self.all_moves):
            self.view_index += 1
            self.update_board_state()

    def go_end(self):
        self.view_index = len(self.all_moves)
        self.update_board_state()
        
    def closeEvent(self, event):
        self.engine_worker.stop()
        self.engine_worker.wait()
        event.accept()

def main():
    if check_engine():
        print("Stockfish loaded successfully")
    else:
        print("Error: detailed error logged in check_engine")

    app = QApplication(sys.argv)
    
    # Dialog
    dialog = SetupDialog()
    if dialog.exec():
        config = dialog.result_config
        window = MainWindow(config)
        window.show()
        sys.exit(app.exec())
    else:
        sys.exit()

if __name__ == "__main__":
    main()
