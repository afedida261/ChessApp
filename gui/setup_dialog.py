from PyQt6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QRadioButton, QButtonGroup, QSlider, QPushButton, QGroupBox
from PyQt6.QtCore import Qt

class SetupDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Game Setup")
        self.resize(300, 400)
        self.result_config = {}
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()
        self.setLayout(layout)

        # Mode
        mode_group = QGroupBox("Mode")
        mode_layout = QVBoxLayout()
        self.rb_play = QRadioButton("Play Game")
        self.rb_puzzle = QRadioButton("Training Puzzles")
        self.rb_play.setChecked(True)
        mode_layout.addWidget(self.rb_play)
        mode_layout.addWidget(self.rb_puzzle)
        mode_group.setLayout(mode_layout)
        layout.addWidget(mode_group)
        
        # Color
        color_group = QGroupBox("Your Color")
        color_layout = QHBoxLayout()
        self.rb_white = QRadioButton("White")
        self.rb_black = QRadioButton("Black")
        self.rb_random = QRadioButton("Random")
        self.rb_white.setChecked(True)
        self.color_bg = QButtonGroup()
        self.color_bg.addButton(self.rb_white)
        self.color_bg.addButton(self.rb_black)
        self.color_bg.addButton(self.rb_random)
        color_layout.addWidget(self.rb_white)
        color_layout.addWidget(self.rb_black)
        color_layout.addWidget(self.rb_random)
        color_group.setLayout(color_layout)
        layout.addWidget(color_group)

        # Difficulty
        diff_group = QGroupBox("Opponent Strength (Elo)")
        diff_layout = QVBoxLayout()
        
        self.elo_label = QLabel("1500")
        self.elo_slider = QSlider(Qt.Orientation.Horizontal)
        self.elo_slider.setRange(1350, 2850)
        self.elo_slider.setValue(1500)
        self.elo_slider.valueChanged.connect(lambda v: self.elo_label.setText(str(v)))
        
        diff_layout.addWidget(self.elo_label)
        diff_layout.addWidget(self.elo_slider)
        diff_group.setLayout(diff_layout)
        layout.addWidget(diff_group)

        # Start Button
        self.btn_start = QPushButton("Start")
        self.btn_start.clicked.connect(self.accept_config)
        layout.addWidget(self.btn_start)

    def accept_config(self):
        mode = "play" if self.rb_play.isChecked() else "puzzle"
        
        if self.rb_white.isChecked(): color = "white"
        elif self.rb_black.isChecked(): color = "black"
        else: color = "random"
        
        self.result_config = {
            "mode": mode,
            "color": color,
            "elo": self.elo_slider.value()
        }
        self.accept()
