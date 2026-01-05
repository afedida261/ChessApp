try:
    from PyQt6.QtMultimedia import QSoundEffect
    print("QtMultimedia OK")
except ImportError:
    print("QtMultimedia MISSING")
