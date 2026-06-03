from pathlib import Path

BASE_W, BASE_H = 1672, 941
FPS = 60

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets" / "the_last_promise"
DATA = ROOT / "data"
SAVE_FILE = DATA / "savegame.json"
