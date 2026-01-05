import os
import subprocess
import sys

def check_engine():
    """
    Checks if the Stockfish binary exists and is executable.
    Tries to launch it and verify it replies to 'uci'.
    """
    # Define the path to the stockfish binary relative to the project root
    # Assuming this script is run from the project root or the paths are handled correctly
    # Adjusting path to be relative to the expected execution directory (project root)
    binary_path = os.path.join("stockfish", "stockfish-windows-x86-64-avx2.exe")

    if not os.path.exists(binary_path):
        print(f"Error: Stockfish binary not found at {binary_path}")
        return False

    try:
        # Start the process
        process = subprocess.Popen(
            binary_path,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        # Send 'uci' command
        process.stdin.write("uci\n")
        process.stdin.flush()

        # Read output
        while True:
            line = process.stdout.readline()
            if not line:
                break
            line = line.strip()
            if line.startswith("id name Stockfish"):
                process.terminate()
                return True
            if line == "uciok":
                # Fallback if id name isn't caught immediately, though it usually is first
                process.terminate()
                return True
        
        process.terminate()
        return False

    except Exception as e:
        print(f"Error running Stockfish: {e}")
        return False
