import csv
import random
import os

def load_puzzles(csv_path):
    puzzles = []
    if not os.path.exists(csv_path):
        return []
    
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            puzzles.append(row)
    return puzzles

def get_random_puzzle(puzzles):
    if not puzzles:
        return None
    return random.choice(puzzles)
