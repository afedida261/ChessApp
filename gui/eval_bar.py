from PyQt6.QtWidgets import QWidget
from PyQt6.QtGui import QPainter, QColor, QBrush, QPen
from PyQt6.QtCore import Qt

class EvalBar(QWidget):
    def __init__(self):
        super().__init__()
        self.score_cp = 0 # Centipawns. Positive = White advantage.
        self.setFixedWidth(30)

    def set_score(self, cp):
        """
        Update the score in centipawns.
        cp: integer, e.g. 150 for +1.5.
        Use large numbers for mate (e.g. 10000).
        """
        self.score_cp = cp
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        
        # Draw background
        rect = self.rect()
        width = rect.width()
        height = rect.height()
        
        # Calculate split point
        # Range: -1000 to +1000 CP (approx 10 pawns)
        # 0 CP => 50%
        # +1000 CP => 100% (White full)
        # -1000 CP => 0% (Black full)
        
        clamped_score = max(-1000, min(1000, self.score_cp))
        percent_white = 0.5 + (clamped_score / 2000.0)
        
        # Qt coordinates: y=0 is top.
        # If percent_white is 1.0 (100%), we want white to cover everything.
        # So black part starts at Height (0 height).
        # Split Y coordinate:
        split_y = int(height * (1.0 - percent_white))
        
        # Draw White (Top part of bars usually implies White advantage is Up? 
        # Standard: White is bottom if we think of it as a liquid level?
        # Actually usually Eval Bar: Top is White advantage (if White is on bottom of board).
        # Let's align with White pieces at bottom.
        # If White is winning (positive), white bar grows from ???
        # Actually usually:
        # Whole bar is split. White part and Black part.
        # If +Inf, White fills whole bar.
        # If -Inf, Black fills whole bar.
        # If 0, 50/50.
        
        # If we render White at Top or Bottom?
        # Usually White is Top in graph, but visually on side of board?
        # Let's assume White rect is the "Top" part simply because positive is up.
        
        # Draw White Top Rect
        painter.fillRect(0, 0, width, split_y, Qt.GlobalColor.black) # Wait.
        
        # If score is +1000 (White winning), percent_white = 1.0. split_y = 0.
        # So we draw Black from 0 to 0 (empty). And White from 0 to H?
        # Let's draw Black rect from 0 to split_y. And White rect from split_y to H.
        # So if split_y is 0 (White win), Black is empty. White is full.
        # If split_y is H (Black win), Black is full.
        
        # BUT standard convention: White is winning -> White bar is large.
        # Black is on top?? No, usually bar color corresponds to player color.
        # Let's stick to: Top half is Black's territory, Bottom half is White's.
        # If White has advantage, White's bottom bar pushes up.
        # So Black rect is (0, 0, w, split_y). White rect is (0, split_y, w, h-split_y).
        
        painter.fillRect(0, 0, width, split_y, Qt.GlobalColor.black)
        painter.fillRect(0, split_y, width, height - split_y, Qt.GlobalColor.white)
        
        # Draw border
        painter.setPen(QPen(Qt.GlobalColor.gray, 1))
        painter.drawRect(0, 0, width-1, height-1)
