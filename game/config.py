# -*- coding: utf-8 -*-
"""河岸风云 · 规则与棋盘配置"""
from collections import OrderedDict

COLS = "abcdefghij"
ROWS = list(range(1, 12))

# 线路类型: HSR=高速铁路  RAIL=铁路  HWY=高速公路  ROAD=公路
ROW_TYPE = {11: "HSR", 10: "ROAD", 9: "HWY", 8: "ROAD", 7: "HWY", 6: "RAIL",
            5: "HWY", 4: "ROAD", 3: "HWY", 2: "ROAD", 1: "HSR"}
COL_TYPE = {"a": "HSR", "b": "HWY", "c": "HWY", "d": "ROAD", "e": "RAIL",
            "f": "RAIL", "g": "ROAD", "h": "HWY", "i": "HWY", "j": "HSR"}

TYPE_CN = {"HSR": "高速铁路", "RAIL": "铁路", "HWY": "高速公路", "ROAD": "公路"}

# 炮台山：四角围成的方格 (左列, 右列, 下行, 上行)
CANNONS = [
    dict(id="C0", cols=("b", "c"), rows=(4, 5)),
    dict(id="C1", cols=("b", "c"), rows=(7, 8)),
    dict(id="C2", cols=("h", "i"), rows=(7, 8)),
    dict(id="C3", cols=("h", "i"), rows=(3, 4)),
]
CANNON_BY_ID = {c["id"]: c for c in CANNONS}
MAX_SHOTS = 5


def grid_nodes():
    return [f"{c}{r}" for c in COLS for r in ROWS]


GRID_NODES = grid_nodes()
GRID_INDEX = {n: (COLS.index(n[0]), ROWS.index(int(n[1:]))) for n in GRID_NODES}


def cannon_corners(cid):
    c = CANNON_BY_ID[cid]
    l, r = c["cols"]
    d, u = c["rows"]
    return [f"{l}{d}", f"{l}{u}", f"{r}{d}", f"{r}{u}"]


def cannon_center(cid):
    c = CANNON_BY_ID[cid]
    ci = (COLS.index(c["cols"][0]) + COLS.index(c["cols"][1])) / 2
    ri = (c["rows"][0] + c["rows"][1]) / 2
    return ci, ri  # 以列索引、行号表示


def death_zone(cid):
    """以炮台方格为中心的 3x3 个方格覆盖的所有交叉点（16 个点）"""
    c = CANNON_BY_ID[cid]
    i1 = max(0, COLS.index(c["cols"][0]) - 1)
    i2 = min(len(COLS) - 1, COLS.index(c["cols"][1]) + 1)
    r1 = max(1, c["rows"][0] - 1)
    r2 = min(11, c["rows"][1] + 1)
    return [f"{COLS[i]}{r}" for i in range(i1, i2 + 1) for r in range(r1, r2 + 1)]


NODE_CANNON = {}      # 四角交叉点 -> 炮台 id
for _c in CANNONS:
    for _corner in cannon_corners(_c["id"]):
        NODE_CANNON[_corner] = _c["id"]
CANNON_AT_CORNER = NODE_CANNON

# 设施
HQS = {"black": "d8", "white": "g8"}
CAMPS = {"d4", "d2", "g4", "g2"}
AIRPORTS = ["b10", "b2", "i10", "i2"]
ALL_AIRPORTS = set(AIRPORTS)
FACILITY = {}
for _s, _n in HQS.items():
    FACILITY[_n] = ("hq", _s)
for _n in CAMPS:
    FACILITY[_n] = ("camp", None)
for _n in AIRPORTS:
    FACILITY[_n] = ("airport", None)

# 安全区（大本营 + 营）与停留上限：每个棋子终身累计最多停留 5 个己方回合
SAFE_ZONES = set(CAMPS) | set(HQS.values())
SAFE_MAX_TURNS = 5

# 棋子
RANK = {"KING": 0, "PAWN": 1, "MINISTER": 2, "NOBLE": 3, "ROOK": 4, "QUEEN": 5}
PIECE_COUNT = OrderedDict([
    ("KING", 1), ("QUEEN", 1), ("ROOK", 2), ("NOBLE", 2), ("MINISTER", 3),
    ("PAWN", 5), ("MINE", 5), ("BOMB", 5), ("FLAG", 1),
])
PIECE_CN = {"KING": "王", "QUEEN": "后", "ROOK": "车", "NOBLE": "贵族", "MINISTER": "丞相",
            "PAWN": "兵", "MINE": "地雷", "BOMB": "炸弹", "FLAG": "旗"}
PIECE_GLYPH = {"KING": "王", "QUEEN": "后", "ROOK": "车", "NOBLE": "贵", "MINISTER": "相",
               "PAWN": "兵", "MINE": "雷", "BOMB": "炸", "FLAG": "旗"}
# 可移动棋子：王、后、车、贵族、丞相、兵、炸弹（炸弹可沿线移动，触动任何敌方棋子会同归于尽）
MOVABLE = {"KING", "QUEEN", "ROOK", "NOBLE", "MINISTER", "PAWN", "BOMB"}
SIDE_CN = {"white": "白方", "black": "黑方"}


def side_zone(side):
    """己方布阵半区"""
    cols = "abcde" if side == "black" else "fghij"
    return {f"{c}{r}" for c in cols for r in ROWS}


def setup_allowed(side):
    """布阵允许的格子：己方半区、排除大本营/营/机场"""
    return {n for n in side_zone(side) if n not in FACILITY}


def can_capture(att, dfn):
    """吃子判定（对普通棋子；炸弹与被炸目标走同归于尽逻辑）"""
    if att in ("KING", "BOMB", "MINE") or dfn in ("BOMB", "MINE", "FLAG"):
        return False
    if dfn == "KING":
        return True
    if att == "PAWN":
        return dfn in ("PAWN", "QUEEN", "KING")
    return RANK[att] >= RANK[dfn]


def node_exists(n):
    return n in GRID_INDEX or n in CANNON_BY_ID