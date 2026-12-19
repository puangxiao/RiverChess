# -*- coding: utf-8 -*-
"""ASCII-named launcher (avoids cmd/batch encoding issues)."""
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
GAME_DIR = os.path.join(ROOT, "game")
if GAME_DIR not in sys.path:
    sys.path.insert(0, GAME_DIR)

from ui import main  # noqa: E402

if __name__ == "__main__":
    main()