"""Sums over the sheets. Their language and its index are the game's own (app/ashfall_app/design), so `app` goes on the path."""
import sys
from pathlib import Path

APP = str(Path(__file__).resolve().parents[3] / "app")
if APP not in sys.path:
    sys.path.append(APP)
