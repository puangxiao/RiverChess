# -*- coding: utf-8 -*-
"""河岸风云 · 电脑 AI（布阵 + 前瞻搜索）

难度 1~8 级（每一级都会计算对手的应手）：
  1 新手：看一步反击，但判断噪声大、偶尔走软着
  2 初级：看对手最佳一步应手，会吃子并避开明显送子
  3 中级：向前算两步，会权衡交换、炮台火力与机场奇袭
  4 高级：向前算三步，能发现对手的连续威胁与反击
  5 大师：向前算四步，统筹王旗安全、子力交换、炮台与机场
  6 宗师：深度前瞻 10 步，沿主变化预判双方连续应手与战术陷阱
  7 传奇：深度前瞻 15 步，统筹全局攻防、王旗安全与炮机联动
  8 棋圣：深度前瞻 50 步，长线推演中后盘转换与终盘杀势
"""
import itertools
import random
import time
from config import (COLS, ROWS, GRID_INDEX, FACILITY, death_zone, PIECE_COUNT,
                    setup_allowed, CANNON_BY_ID, CANNONS, NODE_CANNON,
                    cannon_corners, MOVABLE, ALL_AIRPORTS, CAMPS, HQS)

VALUE = {"KING": 1000, "QUEEN": 90, "ROOK": 60, "NOBLE": 42, "MINISTER": 30,
         "PAWN": 12, "MINE": 18, "BOMB": 18, "FLAG": 5000}
WIN_SCORE = 10 ** 9
INF = float("inf")
CANNON_IDS = [c["id"] for c in CANNONS]

LEVEL_NAMES = {
    1: "1 级 · 新手",
    2: "2 级 · 初级",
    3: "3 级 · 中级",
    4: "4 级 · 高级",
    5: "5 级 · 大师",
    6: "6 级 · 宗师",
    7: "7 级 · 传奇",
    8: "8 级 · 棋圣",
}
LEVEL_DESC = {
    1: "会看对手一步反击，但判断较粗、偶尔走软着，适合新手",
    2: "会算对手最佳一步应手，减少漏看吃子与拔旗威胁",
    3: "提前算两步，会权衡交换，并主动使用炮台与飞机",
    4: "提前算三步，善于利用炮台火力和飞机奇袭",
    5: "深度前瞻四步，统筹王旗安全、子力交换、炮台与机场",
    6: "提前前瞻 10 步，预判双方连续应手与战术陷阱",
    7: "提前前瞻 15 步，统筹全局、算尽王旗攻防与炮机联动",
    8: "提前前瞻 50 步，长线推演中后盘转换与终盘杀势",
}

# 每一级都带前瞻：depth 为根节点之后继续搜索的层数；width 为候选宽度
# 6~8 级使用“深层主变化前瞻”：对根节点每个高分候选，按双方最佳应手向前推演
# depth 层（用快速候选评分降低每层开销），从而在可接受时间内真正走完 10 / 15 / 50 步。
LEVEL_CFG = {
    1: {"depth": 1, "width": 8,  "reply_width": 4, "noise": 28.0, "blunder": 0.32, "budget": 0.18},
    2: {"depth": 1, "width": 12, "reply_width": 5, "noise": 10.0, "blunder": 0.10, "budget": 0.22},
    3: {"depth": 2, "width": 14, "reply_width": 6, "noise": 3.0,  "blunder": 0.0,  "budget": 0.32},
    4: {"depth": 3, "width": 16, "reply_width": 6, "noise": 0.0,  "blunder": 0.0,  "budget": 0.48},
    5: {"depth": 4, "width": 18, "reply_width": 7, "noise": 0.0,  "blunder": 0.0,  "budget": 0.70},
    6: {"depth": 10, "width": 12, "reply_width": 5, "branch": 2, "noise": 0.0, "blunder": 0.0, "budget": 2.2},
    7: {"depth": 15, "width": 14, "reply_width": 6, "branch": 2, "noise": 0.0, "blunder": 0.0, "budget": 3.4},
    8: {"depth": 50, "width": 12, "reply_width": 6, "branch": 2, "noise": 0.0, "blunder": 0.0, "budget": 7.0},
}


def _balanced_nodes(side):
    """挑出 25 个均衡的布阵格：5 列每列恰好 5 枚，11 行每行 2~3 枚（随机 3 行放 3 枚，其余放 2 枚）。

    这样既能充分随机、每次都不一样，又不会出现所有棋子挤在一两条线上、一侧空荡荡的“偏”布局。
    """
    cols = list("abcde" if side == "black" else "fghij")
    allowed = setup_allowed(side)
    for _attempt in range(300):
        extra_rows = set(random.sample(list(ROWS), 3))
        need = {r: (3 if r in extra_rows else 2) for r in ROWS}   # 每行需要放几枚
        order = cols[:]
        random.shuffle(order)
        chosen = {}

        def backtrack(i):
            if i == len(order):
                return True
            c = order[i]
            avail = [r for r in ROWS if need[r] > 0 and f"{c}{r}" in allowed]
            if len(avail) < 5:
                return False
            random.shuffle(avail)
            avail.sort(key=lambda r: -need[r])     # 优先填还缺得多的行
            for combo in itertools.combinations(avail, 5):
                for r in combo:
                    need[r] -= 1
                chosen[c] = combo
                if backtrack(i + 1):
                    return True
                for r in combo:
                    need[r] += 1
                chosen.pop(c, None)
            return False

        if backtrack(0):
            nodes = [f"{c}{r}" for c in cols for r in chosen[c]]
            if len(nodes) == 25 and len(set(nodes)) == 25 and all(n in allowed for n in nodes):
                return nodes
    # 极端兜底（几乎不会走到）：均匀随机抽 25 格，再尽量让各列平均
    nodes = []
    for c in cols:
        pool = [f"{c}{r}" for r in ROWS if f"{c}{r}" in allowed]
        nodes += random.sample(pool, min(5, len(pool)))
    rest = [n for n in sorted(allowed) if n not in nodes]
    random.shuffle(rest)
    return (nodes + rest)[:25]


def _all_kinds():
    kinds = []
    for k, c in PIECE_COUNT.items():
        kinds += [k] * c
    return kinds


def _keep_key_pieces_back(pairs, side):
    """随机布阵时把王、旗放到靠后的三列（其余位置完全随机），避免随机到最前排直接送掉。"""
    pairs = [list(p) for p in pairs]
    rear = set("abc" if side == "black" else "hij")
    for idx, (k, n) in enumerate(pairs):
        if k in ("FLAG", "KING") and n[0] not in rear:
            cand = [j for j, (k2, n2) in enumerate(pairs)
                    if n2[0] in rear and k2 not in ("FLAG", "KING")]
            j = random.choice(cand)
            pairs[idx][1], pairs[j][1] = pairs[j][1], pairs[idx][1]
    return [(k, n) for k, n in pairs]


def random_setup(side):
    """均衡随机布阵（玩家点“随机布阵”/新手 AI 用）：
    25 枚棋子的落点按行列均衡铺开，兵种随机打散，每次点击结果都不一样。"""
    nodes = _balanced_nodes(side)
    kinds = _all_kinds()
    random.shuffle(kinds)
    return _keep_key_pieces_back(list(zip(kinds, nodes)), side)


def ai_setup(side):
    """电脑常规布阵：同样按行列均衡铺开，但把旗、王、地雷、炸弹放在靠后三列，能打能守。"""
    nodes = _balanced_nodes(side)
    rear = set("abc" if side == "black" else "hij")
    rear_nodes = [n for n in nodes if n[0] in rear]
    other_nodes = [n for n in nodes if n[0] not in rear]
    random.shuffle(rear_nodes)
    random.shuffle(other_nodes)
    special = ["FLAG", "KING"] + ["MINE"] * PIECE_COUNT["MINE"] + ["BOMB"] * PIECE_COUNT["BOMB"]
    special_set = {"FLAG", "KING", "MINE", "BOMB"}
    mobile = [k for k in _all_kinds() if k not in special_set]
    random.shuffle(special)
    random.shuffle(mobile)
    chosen_rear = rear_nodes[:len(special)]
    mobile_nodes = other_nodes + rear_nodes[len(special):]
    pairs = list(zip(special, chosen_rear)) + list(zip(mobile, mobile_nodes))
    random.shuffle(pairs)
    return pairs


def choose_setup_actions(side, level=3):
    plan = random_setup(side) if level <= 1 else ai_setup(side)
    return [{"type": "place", "kind": k, "node": n} for k, n in plan]


# ============================================================
# 基础工具
# ============================================================
def _enemy(side):
    return "black" if side == "white" else "white"


def _active(p):
    return (not p.get("dead")) and (p.get("node") is not None or p.get("air"))


def _dist(a, b):
    ia = GRID_INDEX.get(a)
    ib = GRID_INDEX.get(b)
    if ia is None or ib is None:
        return 99
    return abs(ia[0] - ib[0]) + abs(ia[1] - ib[1])


CANNON_DIST = {
    cid: {n: min(_dist(n, c) for c in cannon_corners(cid)) for n in GRID_INDEX}
    for cid in CANNON_IDS
}
AIRPORT_DIST = {
    n: min(_dist(n, a) for a in ALL_AIRPORTS) for n in GRID_INDEX
}


def _flag_node(state, side):
    for p in state.pieces:
        if p["side"] == side and p["kind"] == "FLAG" and not p.get("dead") and p.get("node"):
            return p["node"]
    return None


def _king_node(state, side):
    for p in state.pieces:
        if p["side"] == side and p["kind"] == "KING" and not p.get("dead") and p.get("node"):
            return p["node"]
    return None


def _zone_info(state, cid, side):
    """返回炮台 3×3 覆盖区内 (敌方总价值, 我方总价值)。大本营、营免疫，旗不计。"""
    board = {p["node"]: p for p in state.pieces
             if p.get("node") is not None and not p.get("dead")}
    enemy_v = own_v = 0
    for n in death_zone(cid):
        fac = FACILITY.get(n)
        if fac is not None and fac[0] in ("hq", "camp"):
            continue
        p = board.get(n)
        if p is None or p["kind"] == "FLAG":
            continue
        v = VALUE.get(p["kind"], 10)
        if p["kind"] == "KING":
            v += 5000
        if p["side"] == side:
            own_v += v
        else:
            enemy_v += v
    return enemy_v, own_v


def _nearest_enemy_distance(state, node, side, exclude_king=True):
    best = 8
    for p in state.pieces:
        if p["side"] == side or p.get("dead"):
            continue
        pn = p.get("node")
        if pn is None or p["kind"] not in MOVABLE:
            continue
        if exclude_king and p["kind"] == "KING":
            continue
        d = _dist(node, pn)
        if d < best:
            best = d
    return best


# ============================================================
# 炮台评分
# ============================================================
def _cannon_mount_score(state, cid, side, piece):
    shots = state.shots.get(cid, 0)
    if shots <= 0:
        return -200.0
    ev, ov = _zone_info(state, cid, side)
    if ov >= 5000:
        return -5000.0                       # 己方王在覆盖区内，避免误伤
    ev = min(ev, 180.0)
    ov = min(ov, 180.0)
    score = 18.0 + min(shots, 5) * 1.8
    if ev > 0:
        net = ev - ov * 1.8
        if net > 0:
            score += 12.0 + net * 1.05
        else:
            score += net * 0.85
    else:
        score += 2.0                         # 空炮台也有区域威慑价值
    # 价值高的棋子优先留在外面进攻，炮台更偏向让兵/相/贵族/炸弹操作
    score -= max(0.0, VALUE.get(piece["kind"], 10) - 42) * 0.14
    return score


def _fire_action_score(state, cid, side):
    ev, ov = _zone_info(state, cid, side)
    if ev <= 0:
        return -120.0
    if ov >= 5000:
        return -500000.0                     # 绝不误伤己方王
    if ev >= 5000:                           # 敌王在覆盖区内，一炮制胜
        return 200000.0 - min(ov, 400) * 2.0
    net = ev - ov * 2.2
    if net <= 0:
        return net - 15.0
    return 22.0 + net * 1.25


# ============================================================
# 机场与降落评分
# ============================================================
def _after_landing_state(state, piece, airport):
    st = state.__class__.from_dict(state.to_dict())
    p = next((q for q in st.pieces if q["id"] == piece["id"]), None)
    if p is None:
        return st, None
    p["node"] = airport
    p.pop("air", None)
    return st, p


def _landing_quality(state, side, piece, airport):
    """评估棋子降落在指定机场后的战略价值与风险（考虑敌方下一步能吃它）。"""
    enemy = _enemy(side)
    flag = _flag_node(state, enemy)
    king = _king_node(state, enemy)
    score = 0.0
    if flag:
        score += (18 - _dist(airport, flag)) * 2.2
    if king:
        score += max(0, 12 - _dist(airport, king)) * 0.45

    ci = GRID_INDEX[airport][0]
    on_enemy_half = ci >= 5 if side == "black" else ci < 5
    if on_enemy_half:
        score += 3.0

    st, landed = _after_landing_state(state, piece, airport)
    if landed is None:
        return score

    # 下一回合自己是否可以直接拔旗
    if flag:
        st.turn = side
        try:
            if flag in st.legal_dests(airport):
                score += 140.0
        except Exception:
            pass

    # 降落要占用当前回合，之后轮到对手；评估对手是否能立刻吃/换掉它
    st.turn = enemy
    worst_loss = -INF
    for q in st.pieces:
        if q["side"] != enemy or q.get("dead"):
            continue
        qn = q.get("node")
        if qn is None:
            continue
        if q["kind"] not in MOVABLE and qn not in CANNON_BY_ID:
            continue
        try:
            dests = st.legal_dests(qn)
        except Exception:
            continue
        typ = dests.get(airport)
        if typ == "capture":
            cand = VALUE.get(landed["kind"], 10)
        elif typ == "suicide":
            cand = VALUE.get(landed["kind"], 10) - VALUE.get(q["kind"], 10)
        else:
            continue
        if cand > worst_loss:
            worst_loss = cand
    if worst_loss > 0:
        score -= worst_loss * 1.15
    return score


def _takeoff_score(state, node, piece):
    side = piece["side"]
    targets = [a for a in ALL_AIRPORTS if a != node and state.piece_at(a) is None]
    if not targets:
        return -1000.0
    cur = _landing_quality(state, side, piece, node)
    best = max(_landing_quality(state, side, piece, a) for a in targets)
    gain = best - cur
    # 起飞占一回合；只有明显改善落点或逃离当前威胁时才值得起飞
    return 10.0 + gain * 1.15


def _airport_staging_score(state, side, piece, dst):
    targets = [a for a in ALL_AIRPORTS if a != dst and state.piece_at(a) is None]
    if not targets:
        return 0.0
    cur = _landing_quality(state, side, piece, dst)
    best = max(_landing_quality(state, side, piece, a) for a in targets)
    gain = best - cur
    if gain <= 1.0:
        return 0.0
    return min(30.0, 8.0 + gain * 0.9)


def _plane_setup_bonus(state, side, src, dst, piece):
    """引导棋子去机场搭乘飞机；不鼓励王乘机。"""
    kind = piece["kind"]
    if kind == "KING" or kind not in MOVABLE:
        return 0.0
    if dst in ALL_AIRPORTS:
        return _airport_staging_score(state, side, piece, dst)
    if state.airborne_piece(side) is not None:
        return 0.0
    for p in state.pieces:
        if p["side"] == side and not p.get("dead") and p.get("node") in ALL_AIRPORTS:
            return 0.0
    if all(state.piece_at(a) is not None for a in ALL_AIRPORTS):
        return 0.0
    d0 = AIRPORT_DIST.get(src, 99)
    d1 = AIRPORT_DIST.get(dst, 99)
    if d0 <= 5 and d1 < d0:
        return 2.6 if VALUE.get(kind, 10) <= 42 else 1.8
    return 0.0


def _cannon_setup_bonus(state, side, src, dst, piece):
    """引导合适棋子去空炮台四角，并积极登台控制 3×3 致命区。"""
    kind = piece["kind"]
    if kind == "KING" or kind not in MOVABLE:
        return 0.0
    if dst in NODE_CANNON:
        cid = NODE_CANNON[dst]
        if state.piece_at(cid) is None and state.shots.get(cid, 0) > 0:
            ev, ov = _zone_info(state, cid, side)
            ev = min(ev, 160.0)
            ov = min(ov, 160.0)
            val = 12.0 + ev * 0.15 - ov * 0.25
            if VALUE.get(kind, 10) <= 30:
                val += 3.0                   # 更倾向派兵/相去操作炮台
            return max(4.0, val)
    open_cids = [cid for cid in CANNON_IDS
                 if state.piece_at(cid) is None and state.shots.get(cid, 0) > 0]
    if not open_cids:
        return 0.0
    best_gain = 0.0
    for cid in open_cids:
        m = CANNON_DIST[cid]
        a = m.get(src, 99)
        b = m.get(dst, 99)
        if a <= 4 and b < a:
            gain = 3.4 if VALUE.get(kind, 10) <= 30 else 2.3
            if gain > best_gain:
                best_gain = gain
    return best_gain


# ============================================================
# 候选着法生成与评分
# ============================================================
def _score_dest(state, src, dst, typ, piece, enemy_goal=None, fast=False):
    side = piece["side"]
    enemy = _enemy(side)
    kind = piece["kind"]

    if typ == "flag":
        return 10_000_000.0
    if typ == "capture":
        target = state.piece_at(dst)
        if target is None:
            return 0.0
        tk = target["kind"]
        if tk == "KING":
            return 1_000_000.0
        tv = VALUE.get(tk, 10)
        bonus = 18.0 + tv * 1.6
        if tk in ("QUEEN", "BOMB"):
            bonus += 12.0
        return bonus
    if typ == "suicide":
        target = state.piece_at(dst)
        if target is None:
            return -50.0
        tk = target["kind"]
        if tk == "KING":
            return 500_000.0
        tv = VALUE.get(tk, 10)
        ov = VALUE.get(kind, 10)
        return tv * 1.45 - ov * 1.55 - 12.0

    if typ == "mount":
        cid = dst if dst in CANNON_BY_ID else src
        return _cannon_mount_score(state, cid, side, piece)

    # 普通移动 / 走下炮台
    score = 0.0
    if kind == "KING":
        if dst in CAMPS or dst == HQS.get(side):
            score += 48.0                    # 营/大本营安全闭锁
            used = int(piece.get("safe_turns", 0))
            if used >= 3:
                score -= (used - 2) * 10.0    # 安全区额度将满，避免久留
        dmin = _nearest_enemy_distance(state, dst, side)
        score += min(dmin, 5) * 5.5
        return score

    goal = enemy_goal
    if goal is None:
        goal = _king_node(state, enemy) if kind == "BOMB" else _flag_node(state, enemy)
    if goal and src in GRID_INDEX and dst in GRID_INDEX:
        score += (_dist(src, goal) - _dist(dst, goal)) * 1.75
    if dst in CAMPS:
        score += 2.5
    if dst in CAMPS or dst == HQS.get(side):
        used = int(piece.get("safe_turns", 0))
        if used >= 3:
            score -= (used - 2) * 8.0     # 安全区额度将满，避免再钻进去
    if typ == "move":
        # 深层搜索节点使用 fast 模式：跳过开销很大的“机场中转收益”重算，
        # 保留吃子 / 炮台 / 冲旗等关键评分，让 10 / 15 步前瞻能真正跑完。
        if not fast:
            score += _plane_setup_bonus(state, side, src, dst, piece)
        score += _cannon_setup_bonus(state, side, src, dst, piece)
    return score


def _gen_candidates(state, side, only_from=None, include_stay=True, fast=False):
    out = []
    if state.phase != "play" or state.winner is not None:
        return out
    enemy = _enemy(side)
    flag_enemy = _flag_node(state, enemy)
    king_enemy = _king_node(state, enemy)

    air = state.airborne_piece(side)
    if air is not None:
        if only_from is not None:
            return out
        for a in state.legal_landings():
            out.append(({"type": "land", "to": a},
                        _landing_quality(state, side, air, a), air))
        return out

    fc = state.forced_dismount(side)
    if fc is not None:
        only_from = fc
        include_stay = False

    must_exit = state.must_exit_safe_now(side)
    for p in state.pieces:
        if p["side"] != side or p.get("dead"):
            continue
        node = p.get("node")
        if node is None:
            continue
        if only_from is not None and node != only_from:
            continue

        if node in CANNON_BY_ID:
            if p["kind"] not in MOVABLE:
                continue
            dests = state.legal_dests(node)
            goal = king_enemy if p["kind"] == "BOMB" else flag_enemy
            for dst, typ in dests.items():
                sc = _score_dest(state, node, dst, typ, p, goal, fast=fast)
                out.append(({"type": "move", "from": node, "to": dst}, sc, p))
            if state.can_fire(node):
                out.append(({"type": "fire", "from": node},
                            _fire_action_score(state, node, side), p))
            continue

        if p["kind"] not in MOVABLE:
            continue
        dests = state.legal_dests(node)
        goal = king_enemy if p["kind"] == "BOMB" else flag_enemy
        for dst, typ in dests.items():
            sc = _score_dest(state, node, dst, typ, p, goal, fast=fast)
            out.append(({"type": "move", "from": node, "to": dst}, sc, p))

        if node in ALL_AIRPORTS and state.can_takeoff(node):
            out.append(({"type": "takeoff", "from": node},
                        _takeoff_score(state, node, p), p))

    if include_stay and fc is None and not must_exit and not state.expired_safe_pieces(side):
        out.append(({"type": "stay"}, 0.0, None))
    return out


# ============================================================
# 局面评估与前瞻搜索
# ============================================================
def _eval_state(state, side):
    """从 side（当前轮到走的一方）的视角评估局面。"""
    w = state.winner
    if w is not None:
        if w == "draw":
            return 0.0
        return float(WIN_SCORE if w == side else -WIN_SCORE)

    active = []
    board = {}
    movable_by_side = {"white": [], "black": []}
    flags = {"white": None, "black": None}
    kings = {"white": None, "black": None}

    for p in state.pieces:
        if not _active(p):
            continue
        active.append(p)
        kind = p["kind"]
        ps = p["side"]
        node = p.get("node")
        if kind == "FLAG":
            flags[ps] = node
        elif kind == "KING":
            kings[ps] = node
        if node is not None:
            board[node] = p
            if kind in MOVABLE and kind != "KING":
                movable_by_side[ps].append((node, kind))

    score = 0.0
    empty_airports = [a for a in ALL_AIRPORTS if a not in board]

    for p in active:
        ps = p["side"]
        sign = 1.0 if ps == side else -1.0
        kind = p["kind"]
        node = p.get("node")
        score += sign * VALUE.get(kind, 10)

        if kind in ("FLAG", "MINE"):
            continue

        if kind == "KING":
            if node is not None:
                danger = 8
                for n, _k in movable_by_side[_enemy(ps)]:
                    d = _dist(node, n)
                    if d < danger:
                        danger = d
                pos = min(danger, 5) * 4.5
                if node in CAMPS or node == HQS.get(ps):
                    pos += 25.0
                score += sign * pos
            continue

        if kind not in MOVABLE:
            continue

        es = _enemy(ps)
        goal = kings[es] if kind == "BOMB" else flags[es]
        if p.get("air"):
            if goal and empty_airports:
                d = min(_dist(a, goal) for a in empty_airports)
                score += sign * ((18 - d) * 1.25 + 3.0)
            continue

        if node in CANNON_BY_ID:
            shots = state.shots.get(node, 0)
            pos = 12.0 + min(shots, 4) * 2.0
            if shots > 0:
                ev = ov = 0
                for zn in death_zone(node):
                    fac = FACILITY.get(zn)
                    if fac is not None and fac[0] in ("hq", "camp"):
                        continue
                    q = board.get(zn)
                    if q is None or q["kind"] == "FLAG":
                        continue
                    zv = VALUE.get(q["kind"], 10)
                    if q["side"] == ps:
                        ov += zv
                    else:
                        ev += zv
                if ov == 0:
                    pos += min(ev, 150) * 0.18
            score += sign * pos
            continue

        if node is not None and goal:
            d = _dist(node, goal)
            score += sign * ((18 - d) * 1.05)

    return score


def _simulate(state, action):
    st = state.__class__.from_dict(state.to_dict())
    ok, _ = st.apply(action)
    return st if ok else None


def _action_key(act):
    return (act.get("type"), act.get("from"), act.get("to"))


def _action_tag(state, act):
    t = act.get("type")
    if t in ("takeoff", "fire", "land"):
        return t
    if t == "move":
        if act.get("to") in CANNON_BY_ID:
            return "mount"
        if act.get("from") in CANNON_BY_ID:
            return "dismount"
    return "move"


def _shortlist(state, side, width, keep_special=True, fast=False):
    cands = _gen_candidates(state, side, only_from=None, include_stay=True, fast=fast)
    if not cands:
        return []
    ranked = sorted(cands, key=lambda x: x[1], reverse=True)
    chosen = list(ranked[:width])
    if keep_special:
        seen = {_action_key(a) for a, _s, _p in chosen}
        # 保证飞机、开炮、上下炮台不会因排序宽度被漏掉
        for tag in ("fire", "takeoff", "land", "mount"):
            for item in ranked:
                if _action_tag(state, item[0]) == tag:
                    key = _action_key(item[0])
                    if key not in seen:
                        chosen.append(item)
                        seen.add(key)
                    break
    return chosen


class _SearchTimeout(Exception):
    pass


def _negamax(state, side, depth, alpha, beta, width, deadline):
    if time.perf_counter() > deadline:
        raise _SearchTimeout()
    w = state.winner
    if w is not None:
        if w == "draw":
            return 0.0
        return float(WIN_SCORE if w == side else -WIN_SCORE)
    if depth <= 0:
        return _eval_state(state, side)

    if state.turn != side:
        side = state.turn
    cands = _shortlist(state, side, width, keep_special=True)
    if not cands:
        return _eval_state(state, side)

    enemy = _enemy(side)
    best = -INF
    next_width = max(3, width - 1)
    for act, _base, _piece in cands:
        st2 = _simulate(state, act)
        if st2 is None:
            continue
        val = -_negamax(st2, enemy, depth - 1, -beta, -alpha,
                        next_width, deadline)
        if val > best:
            best = val
        if best > alpha:
            alpha = best
        if alpha >= beta:
            break
    if best == -INF:
        return _eval_state(state, side)
    return best


def _deep_policy_move(state, side, branch, deadline):
    """深层前瞻的单步策略：在候选中选一个对当前行棋方评估最好的应手。"""
    if time.perf_counter() > deadline:
        raise _SearchTimeout()
    cands = _shortlist(state, side, branch, keep_special=True, fast=True)
    if not cands:
        return None
    best_val = -INF
    best_act = cands[0][0]
    for act, _base, _piece in cands:
        if time.perf_counter() > deadline:
            raise _SearchTimeout()
        st2 = _simulate(state, act)
        if st2 is None:
            continue
        val = _eval_state(st2, side)
        if val > best_val:
            best_val = val
            best_act = act
    return best_act


def _deep_rollout_value(state, root_side, depth, branch, deadline):
    """沿主变化向前推演 depth 层，返回终点的根方视角评估。"""
    cur = state
    for _ in range(depth):
        if time.perf_counter() > deadline:
            raise _SearchTimeout()
        if cur.winner is not None:
            break
        act = _deep_policy_move(cur, cur.turn, branch, deadline)
        if act is None:
            break
        nxt = _simulate(cur, act)
        if nxt is None:
            break
        cur = nxt
    return _eval_state(cur, root_side)


def _search_deep_root(state, side, level):
    """6~8 级：对每个根候选分别向前推演 10 / 15 / 50 步，选根方评估最高的走法。"""
    cfg = LEVEL_CFG[level]
    deadline = time.perf_counter() + cfg["budget"]
    cands = _shortlist(state, side, cfg["width"], keep_special=True)
    if not cands:
        return None
    depth = cfg["depth"]
    branch = cfg.get("branch", 2)
    scored = []
    best_val = -INF
    best_act = None
    try:
        for act, base, _piece in cands:
            if time.perf_counter() > deadline:
                break
            st2 = _simulate(state, act)
            if st2 is None:
                continue
            val = _deep_rollout_value(st2, side, depth, branch, deadline)
            scored.append((val, act, base))
            if val > best_val:
                best_val = val
                best_act = act
    except _SearchTimeout:
        pass
    if not scored:
        return cands[0][0]
    if best_act is not None:
        return best_act
    return max(scored, key=lambda x: (x[0], x[2]))[1]


def _search_root(state, side, level):
    if level >= 6:
        return _search_deep_root(state, side, level)
    cfg = LEVEL_CFG[level]
    deadline = time.perf_counter() + cfg["budget"]
    cands = _shortlist(state, side, cfg["width"], keep_special=True)
    if not cands:
        return None

    enemy = _enemy(side)
    depth = cfg["depth"]
    reply_width = cfg["reply_width"]
    use_root_ab = level >= 4
    scored = []
    best_val = -INF
    best_act = None

    try:
        for act, base, _piece in cands:
            st2 = _simulate(state, act)
            if st2 is None:
                continue
            if use_root_ab:
                beta = -max(best_val, -INF)
                val = -_negamax(st2, enemy, depth, -INF, beta,
                                reply_width, deadline)
            else:
                val = -_negamax(st2, enemy, depth, -INF, INF,
                                reply_width, deadline)
            scored.append((val, act, base))
            if val > best_val:
                best_val = val
                best_act = act
    except _SearchTimeout:
        pass

    if not scored:
        return best_act or cands[0][0]

    if level <= 3:
        # 低难度保留少量随机与噪声，但所有候选都经过前瞻评估
        noise = cfg["noise"]
        noisy = [(val + random.uniform(-noise, noise), act, base)
                 for val, act, base in scored]
        noisy.sort(key=lambda x: x[0], reverse=True)
        if cfg["blunder"] > 0 and len(noisy) > 1 and random.random() < cfg["blunder"]:
            k = min(3, len(noisy))
            return random.choice(noisy[:k])[1]
        return noisy[0][1]

    return best_act if best_act is not None else scored[0][1]


# ============================================================
# 对外入口
# ============================================================
def choose_action(state, level=3):
    level = max(1, min(8, int(level)))
    if state.phase != "play" or state.winner is not None:
        return {"type": "stay"}
    side = state.turn

    # 空中的棋子必须先降落：直接选战略价值最高且最安全的机场
    air = state.airborne_piece(side)
    if air is not None:
        landings = state.legal_landings()
        if not landings:
            return {"type": "stay"}
        best = max(landings, key=lambda a: _landing_quality(state, side, air, a))
        return {"type": "land", "to": best}

    cands = _gen_candidates(state, side, only_from=None, include_stay=True)
    if not cands:
        return {"type": "stay"}
    act = _search_root(state, side, level)
    return act if act is not None else cands[0][0]


def evaluate_position(state, side):
    """从 side 视角评估局面分值（正数表示 side 占优），供人机判断是否同意对局请求。"""
    if state is None or state.phase != "play":
        return 0.0
    return float(_eval_state(state, side))


def decide_request(kind, state, side, level=3):
    """人机自主决定是否同意对方的「重开 / 认输 / 求和」请求。

    返回 (accepted: bool, reason: str)。等级越低越随和、越容易同意；
    等级越高越看重局面优势，越不愿意在占优时放弃对局。
    """
    lv = max(1, min(8, int(level)))
    if state is None or state.phase != "play" or state.winner is not None:
        return False, "当前不在对局中"
    score = evaluate_position(state, side)

    if kind == "draw":
        # 1 级最随和；等级越高越不愿在占优时和棋（8 级最看重胜负）
        thresholds = {1: 120.0, 2: 45.0, 3: 0.0, 4: -50.0, 5: -100.0, 6: -140.0, 7: -180.0, 8: -205.0}
        ok = score <= thresholds[lv]
        if ok:
            return True, "电脑同意和棋。"
        return False, "电脑认为自己局面不差，拒绝求和，对局继续。"

    if kind == "restart":
        # 1 级基本都同意；等级越高越不愿在占优时重开
        thresholds = {1: 1e9, 2: 200.0, 3: 80.0, 4: 0.0, 5: -80.0, 6: -120.0, 7: -160.0, 8: -190.0}
        ok = score <= thresholds[lv]
        if ok:
            return True, "电脑同意重开。"
        return False, "电脑认为自己局面占优，拒绝重开，对局继续。"

    if kind == "surrender":
        # 3~8 级会接受任何认输；低等级在自认为大劣时可能拒绝，继续对弈
        floors = {1: -120.0, 2: -200.0, 3: -1e9, 4: -1e9, 5: -1e9, 6: -1e9, 7: -1e9, 8: -1e9}
        ok = score >= floors[lv]
        if ok:
            return True, "电脑接受认输。"
        return False, "电脑觉得胜负未定，拒绝接受认输，对局继续。"

    return False, "未知请求"