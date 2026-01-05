from PyQt6.QtCore import QThread, pyqtSignal
import chess
import chess.engine
import os

class AnalysisWorker(QThread):
    progress_update = pyqtSignal(int, int) # current, total
    analysis_complete = pyqtSignal(list) # list of dicts: {move_idx, played_move, best_move, score_diff, classification}
    
    def __init__(self, move_list):
        super().__init__()
        self.move_list = move_list # List of chess.Move objects
        self.engine_path = os.path.join("stockfish", "stockfish-windows-x86-64-avx2.exe")

    def run(self):
        results = []
        board = chess.Board()
        
        # We need to analyze each move.
        # Ideally we check the evaluation BEFORE the move is made (to see best move)
        # and compare it with the evaluation AFTER the move (or rather, the eval of the move played).
        
        if not os.path.exists(self.engine_path):
            print("Engine not found for analysis")
            return

        try:
            # We use python-chess engine wrapper for synchronous analysis convenience
            # or we could implement raw UCI if needed, but python-chess is cleaner for one-off analysis tasks.
            # Assuming 'chess.engine' is available (part of python-chess).
            with chess.engine.SimpleEngine.popen_uci(self.engine_path) as engine:
                engine.configure({"UCI_LimitStrength": False}) # Analyze at max strength
                
                total_moves = len(self.move_list)
                
                for i, move in enumerate(self.move_list):
                    self.progress_update.emit(i+1, total_moves)
                    
                    # Position BEFORE move
                    # We want to know:
                    # 1. Best move in this position.
                    # 2. Evaluation of this position (Best Eval).
                    
                    # Analyze position
                    info = engine.analyse(board, chess.engine.Limit(time=0.1)) # Fast analysis per move
                    best_move = info.get("pv")[0] if "pv" in info else None
                    score = info["score"].white().score(mate_score=10000)
                    
                    # Now make the move
                    board.push(move)
                    
                    # Analyze position AFTER move to see score change?
                    # Actually standard method:
                    # Eval of Position A (Best Move) -> Score A
                    # Eval of Position A (Played Move) -> Score B
                    # Difference = Score A - Score B.
                    
                    # To get Score B, we can ask engine to eval Position A searching specifically for Played Move?
                    # Or just see if Played Move == Best Move.
                    
                    # If played move != best move, we need to know how bad it was.
                    # We can use 'multipv' to see if played move is in top list?
                    # Or analyze Position A with root moves?
                    
                    classification = "Normal"
                    
                    if best_move and move == best_move:
                        classification = "Best"
                        diff = 0
                    else:
                        info_after = engine.analyse(board, chess.engine.Limit(time=0.1))
                        score_after = info_after["score"].white().score(mate_score=10000)
                        
                        turn_color = not board.turn # The side that just moved
                        
                        if turn_color == chess.WHITE:
                             # White moved. 
                             # Before: +100. After: +100 -> Delta = 0.
                             # Before: +100. After: -200 -> Delta = 300 (Bad for white).
                             delta = score - score_after
                             prefix = "White's "
                        else:
                             # Black moved.
                             # Before: -100. After: -100 -> Delta = 0.
                             # Before: -100. After: +200 -> Delta = 300 (Bad for black).
                             delta = score_after - score
                             prefix = "Black's "
                            
                        if delta > 300:
                            classification = prefix + "Blunder"
                        elif delta > 100:
                            classification = prefix + "Mistake"
                        else:
                            classification = "Normal"
                            
                    results.append({
                        "move_idx": i,
                        "move_san": board.peek().san(move), # Ensure we store SAN
                        "played_move": move,
                        "best_move": best_move,
                        "classification": classification,
                        "fen": board.fen()
                    })

        except Exception as e:
            print(f"Analysis Failed: {e}")
        
        self.analysis_complete.emit(results)
