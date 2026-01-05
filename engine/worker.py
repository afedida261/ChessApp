from PyQt6.QtCore import QThread, pyqtSignal
import subprocess
import os

class EngineWorker(QThread):
    move_ready = pyqtSignal(str) # UCI move string
    eval_updated = pyqtSignal(int) # score in cp
    
    def __init__(self):
        super().__init__()
        self.process = None
        self.is_running = True
        self.command_queue = [] 

    def configure_rating(self, elo):
        """
        Limit engine strength to specific Elo.
        """
        self.send_command("setoption name UCI_LimitStrength value true")
        self.send_command(f"setoption name UCI_Elo value {elo}")

    def start_engine(self):
        # Locate binary
        binary_path = os.path.join("stockfish", "stockfish-windows-x86-64-avx2.exe")
        if not os.path.exists(binary_path):
            print("Engine binary not found!")
            return False

        try:
            # Creation flags to hide console window on Windows
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            
            self.process = subprocess.Popen(
                binary_path,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                startupinfo=startupinfo
            )
            self.send_command("uci")
            self.send_command("isready")
            return True
        except Exception as e:
            print(f"Failed to start engine: {e}")
            return False

    def send_command(self, cmd):
        if self.process and self.process.stdin:
            try:
                self.process.stdin.write(cmd + "\n")
                self.process.stdin.flush()
            except Exception as e:
                print(f"Error sending command: {e}")

    def start_thinking(self, fen):
        self.send_command(f"position fen {fen}")
        self.send_command("go movetime 1000") # 1 second search

    def stop_thinking(self):
        self.send_command("stop")

    def run(self):
        if not self.start_engine():
            return

        while self.is_running:
            line = self.process.stdout.readline()
            if not line:
                break
            
            line = line.strip()
            # Parse logic
            if line.startswith("bestmove"):
                # Format: bestmove e2e4 ponder ...
                parts = line.split()
                if len(parts) >= 2:
                    move = parts[1]
                    self.move_ready.emit(move)
            
            elif "score cp" in line:
                # info depth 10 ... score cp 50 ...
                try:
                    parts = line.split()
                    idx = parts.index("cp")
                    score = int(parts[idx+1])
                    
                    # If it's black's turn to move, Stockfish output is usually relative to side to move?
                    # "score cp X" means X advantage for side to move.
                    # We want absolute score (Positive = White).
                    # Actually UCI standard: "The score is returned from the perspective of the engine."
                    # No, UCI standard: "score sent is always from the point of view of the side to move" often...
                    # Wait, let's verify.
                    # Standard UCI: "cp <x>" x is in centipawns.
                    # Usually conventional engines report relative score.
                    # If we just display it, the bar might flip.
                    # We need to access board turn to normalize? 
                    # Simpler: The engine doesn't know who "WE" are playing, but it knows the FEN side to move.
                    # If side to move is Black, and score is +100, it means Black is winning by 1 pawn.
                    # We want EvalBar to show Absolute White score.
                    # So if side_to_move == BLACK, Absolute = -Relative.
                    
                    # BUT we don't have board state here easily.
                    # Let's emit the raw Score + Side information? Or just raw score.
                    # Let's fix this in Main Window integration where we know the turn.
                    
                    self.eval_updated.emit(score)
                except:
                    pass
            elif "score mate" in line:
                try:
                    parts = line.split()
                    idx = parts.index("mate")
                    mate_in = int(parts[idx+1])
                    # Mate positive: White wins? OR Side to move wins?
                    # Relative to side to move.
                    # Large score.
                    score = 10000 if mate_in > 0 else -10000
                    self.eval_updated.emit(score)
                except:
                    pass

    def stop(self):
        self.is_running = False
        if self.process:
            self.send_command("quit")
            self.process.terminate()
