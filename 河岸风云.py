# -*- coding: utf-8 -*-
"""河岸风云 · 启动入口（双击运行本文件，或在命令行执行 python 河岸风云.py）"""
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
GAME_DIR = os.path.join(ROOT, "game")
if GAME_DIR not in sys.path:
    sys.path.insert(0, GAME_DIR)

from ui import main  # noqa: E402

if __name__ == "__main__":
    main()