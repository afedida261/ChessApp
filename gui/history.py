from PyQt6.QtWidgets import QWidget, QVBoxLayout, QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QBrush

class HistoryPanel(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()
        self.setLayout(layout)

        self.table = QTableWidget()
        self.table.setColumnCount(2)
        self.table.setHorizontalHeaderLabels(["White", "Black"])
        
        # Disable user selection
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        
        # Adjust header resizing
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        
        self.layout().addWidget(self.table)

    def add_move(self, move_san, is_white):
        """
        Adds a move to the table.
        is_white: True if the move was made by White.
        """
        if is_white:
            # New row
            row = self.table.rowCount()
            self.table.insertRow(row)
            item = QTableWidgetItem(move_san)
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setItem(row, 0, item)
            self.table.scrollToBottom()
        else:
            # Existing row, second column
            row = self.table.rowCount() - 1
            item = QTableWidgetItem(move_san)
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setItem(row, 1, item)
            self.table.scrollToBottom()

    def highlight_move(self, move_index):
        """
        Highlights the move at move_index (0-based half-move index) by changing background color.
        0 = 1. White, 1 = 1. Black, 2 = 2. White...
        pass -1 to clear highlights (start of game)
        """
        # Clear previous highlights
        # (Inefficient to iterate all, but board is small. Or assume mostly last one)
        # Better: just reset all backgrounds? Or keep track of last highlighted?
        # For simplicity reset all (or we could store 'last_highlighted_item')
        
        # Reset entire table background (simple loop)
        for row in range(self.table.rowCount()):
            for col in range(2):
                item = self.table.item(row, col)
                if item:
                    item.setBackground(QBrush(Qt.GlobalColor.white)) # Or default

        if move_index < 0:
            return

        row = move_index // 2
        col = move_index % 2
        
        if row < self.table.rowCount():
            item = self.table.item(row, col)
            if item:
                # Highlight color (e.g. light blue/gray)
                item.setBackground(QColor("#d3d3d3"))

    def reset(self):
        self.table.setRowCount(0)
