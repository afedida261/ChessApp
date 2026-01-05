from PyQt6.QtWidgets import QDialog, QVBoxLayout, QTableWidget, QTableWidgetItem, QHeaderView, QLabel, QProgressBar
from PyQt6.QtCore import Qt, pyqtSignal

class AnalysisReport(QDialog):
    move_selected = pyqtSignal(int) # index of move
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Game Analysis")
        self.resize(400, 600)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()
        self.setLayout(layout)
        
        self.progress = QProgressBar()
        layout.addWidget(self.progress)
        
        self.label = QLabel("Analyzing...")
        layout.addWidget(self.label)
        
        self.table = QTableWidget()
        self.table.setColumnCount(3)
        self.table.setHorizontalHeaderLabels(["Move", "Class", "Best"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.cellClicked.connect(self.on_cell_clicked)
        layout.addWidget(self.table)
        
        # Store data
        self.data = []

    def on_cell_clicked(self, row, col):
        self.move_selected.emit(row)

    def update_progress(self, current, total):
        self.progress.setValue(int((current / total) * 100))
        self.label.setText(f"Analyzing move {current}/{total}...")

    def show_results(self, results):
        self.data = results
        self.label.setText("Analysis Complete")
        self.progress.hide()
        
        self.table.setRowCount(len(results))
        for row, item in enumerate(results):
            # Move
            # We don't have SAN here unless passed, let's use UCI or recompute
            # Actually we passed move object and SAN in generation step if possible?
            # In analysis.py we used board.peek().uci(). Ideally we want SAN.
            
            # Move Column
            self.table.setItem(row, 0, QTableWidgetItem(str(item["played_move"])))
            
            # Class
            cls = item["classification"]
            cls_item = QTableWidgetItem(cls)
            if cls == "Blunder":
                cls_item.setBackground(Qt.GlobalColor.red)
            elif cls == "Mistake":
                cls_item.setBackground(Qt.GlobalColor.yellow)
            elif cls == "Best":
                cls_item.setBackground(Qt.GlobalColor.green)
            self.table.setItem(row, 1, cls_item)
            
            # Best Move
            best = item["best_move"]
            self.table.setItem(row, 2, QTableWidgetItem(str(best) if best else "-"))
