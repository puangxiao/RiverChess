# -*- coding: utf-8 -*-
"""河岸风云 · 电脑 AI（布阵 + 走子启发式）

难度 1~5 级：
  1 新手：大量随机走子，基本不计算得失
  2 初级：会吃子、会向敌旗推进，但判断粗糙、失误多
  3 中级：正常启发式棋力，攻防均衡
  4 高级：向前多算一步，会避开对手的吃子/拔旗威胁
  5 大师：深度计算交换得失，并预判对手走后自己的反击机会
"""
import itertools
import random
from config import (COLS, ROWS, GRID_INDEX, FACILITY, death_zone, PIECE_COUNT,
                    setup_allowed, CANNON_BY_ID, MOVABLE, ALL_AIRPORTS)

VALUE = {"KING": 1000, "QUEEN": 90, "ROOK": 60, "NOBLE": 42, "MINISTER": 30,
         "PAWN": 12, "MINE": 18, "BOMB": 18, "FLAG": 5000}

LEVEL_NAMES = {
    1: "1 级 · 新手",
    2: "2 级 · 初级",
    3: "3 级 · 中级",
    4: "4 级 · 高级",
    5: "5 级 · 大师",
}
LEVEL_DESC = {
    1: "电脑经常随机走子，失误很多，适合第一次上手的玩家",
    2: "电脑会吃子、会朝你的旗推进，但常常漏看威胁",
    3: "正常棋力，攻防均衡，会抢占炮台与要道",
    4: "多算一步，尽量避开送子与被拔旗的危险",
    5: "全力计算：保护王与旗、争取有利交换，并寻找杀王/拔旗机会",
}

# 难度参数（1~3 级）：随机走子概率 / 评分噪声 / 是否启用前瞻
LEVEL_CFG = {
    1: {"rand": 0.65, "noise": 45.0},
    2: {"rand": 0.28, "noise": 18.0},
    3: {"rand": 0.06, "noise": 6.0},
    4: {"rand": 0.0, "noise": 0.0},
    5: {"rand": 0.0, "noise": 0.0},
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


def _dist(a, b):
    ci, ri = GRID_INDEX[a]
    cj, rj = GRID_INDEX[b]
    return abs(ci - cj) + abs(ri - rj)


def _score_dest(state, src, dst, typ, piece):
    if typ == "flag":
        return 10_000_000
    if typ == "capture":
        target = state.piece_at(dst)
        val = VALUE.get(target["kind"], 10) + 20
        if target["kind"] == "KING":
            val += 100_000          # 杀王直接获胜
        return val
    if typ == "suicide":
        target = state.piece_at(dst)
        gained = VALUE.get(target["kind"], 10) if target else 0
        if target is not None and target["kind"] == "KING":
            gained += 100_000
        return gained - VALUE.get(piece["kind"], 10) - 15
    if typ == "mount":
        cid = dst
        if state.shots.get(cid, 0) <= 0:
            return -100
        # 只有死区里有敌方目标、且没有己方棋子时才考虑上炮台
        info = _zone_info(state, cid, piece["side"])
        if info["enemy_value"] > 0 and info["own_value"] == 0:
            return 10 + info["enemy_value"] * 0.1
        return -100
    # move / dismount
    enemy_side = "black" if piece["side"] == "white" else "white"
    goal = None
    for p in state.pieces:
        if p["side"] == enemy_side and p["kind"] == "FLAG" and p["node"]:
            goal = p["node"]
            break
    if goal is None or dst not in GRID_INDEX or src not in GRID_INDEX:
        return random.random() * 2
    gain = (_dist(src, goal) - _dist(dst, goal)) * 1.5
    return gain + random.random() * 3


def _zone_info(state, cid, side):
    enemy = "black" if side == "white" else "white"
    ev = ov = 0
    for n in death_zone(cid):
        fac = FACILITY.get(n)
        if fac and fac[0] in ("hq", "camp"):
            continue
        p = state.piece_at(n)
        if p is None or p["kind"] == "FLAG":
            continue
        val = VALUE.get(p["kind"], 10)
        if p["side"] == side:
            ov += val + (5000 if p["kind"] == "KING" else 0)
        else:
            ev += val + (5000 if p["kind"] == "KING" else 0)
    return {"enemy_value": ev, "own_value": ov}


def _fire_score(state, cid, side):
    info = _zone_info(state, cid, side)
    return info["enemy_value"] - info["own_value"]


def _material(state, side):
    total = 0
    for p in state.pieces:
        if p["side"] == side and p.get("node"):
            total += VALUE.get(p["kind"], 10)
    return total


def _gen_candidates(state, side, only_from=None, include_stay=True):
    """生成 (action, base_score, piece) 列表"""
    out = []
    for p in state.pieces:
        if p["side"] != side or not p.get("node"):
            continue
        node = p["node"]
        if only_from is not None and node != only_from:
            continue
        if node in CANNON_BY_ID:
            # 炮台上的棋子：可下炮台；有炮可开火；也可待命
            dests = state.legal_dests(node)
            for dst, typ in dests.items():
                sc = _score_dest(state, node, dst, typ, p)
                out.append(({"type": "move", "from": node, "to": dst}, sc, p))
            if state.shots.get(node, 0) > 0 and state.can_fire(node):
                fs = _fire_score(state, node, side)
                fsc = fs * 0.8 if fs > 0 else fs * 1.5 - 8
                out.append(({"type": "fire", "from": node}, fsc, p))
            continue
        if p["kind"] not in MOVABLE:
            continue
        dests = state.legal_dests(node)
        for dst, typ in dests.items():
            if typ == "mount":
                sc = _score_dest(state, node, dst, typ, p)
            elif typ in ("flag", "capture", "suicide"):
                sc = _score_dest(state, node, dst, typ, p)
            else:
                sc = _score_dest(state, node, dst, typ, p)
            out.append(({"type": "move", "from": node, "to": dst}, sc, p))
    if include_stay and only_from is None and state.airborne_piece(side) is None \
            and state.forced_dismount(side) is None:
        out.append(({"type": "stay"}, 0.0, None))
    return out


def _simulate(state, action):
    try:
        st2 = state.__class__.from_dict(state.to_dict())
        ok, _ = st2.apply(action)
        return st2 if ok else None
    except Exception:
        return None


def _best_immediate(state, side, want_action=False):
    """某方下一回合能取得的最高即时收益（吃子/杀王/拔旗/自杀交换）"""
    if state.winner is not None:
        return (-10_000_000, None) if want_action else -10_000_000
    if state.airborne_piece(side) is not None or state.forced_dismount(side) is not None:
        return (0, None) if want_action else 0
    best = 0
    best_act = None
    for p in state.pieces:
        if p["side"] != side or not p.get("node"):
            continue
        node = p["node"]
        if node in CANNON_BY_ID or p["kind"] not in MOVABLE:
            continue
        dests = state.legal_dests(node)
        for dst, typ in dests.items():
            if typ == "flag":
                if want_action:
                    return 10_000_000, {"type": "move", "from": node, "to": dst}
                return 10_000_000
            if typ == "capture":
                tg = state.piece_at(dst)
                g = VALUE.get(tg["kind"], 10)
                if tg["kind"] == "KING":
                    g = 100_000
                if g > best:
                    best = g
                    best_act = {"type": "move", "from": node, "to": dst}
            elif typ == "suicide":
                tg = state.piece_at(dst)
                if tg is not None:
                    g = VALUE.get(tg["kind"], 10) - VALUE.get(p["kind"], 10)
                    if tg["kind"] == "KING":
                        g = 100_000
                    if g > best:
                        best = g
                        best_act = {"type": "move", "from": node, "to": dst}
    return (best, best_act) if want_action else best


def _lookahead_score(state, action, base, side, level):
    st2 = _simulate(state, action)
    if st2 is None:
        return -1e12
    if st2.winner == side:
        return 1e9
    enemy = "black" if side == "white" else "white"
    if st2.winner == enemy:
        return -1e9
    diff_before = _material(state, side) - _material(state, enemy)
    diff_after = _material(st2, side) - _material(st2, enemy)
    opp_gain, opp_act = _best_immediate(st2, enemy, True)
    w = 0.85 if level == 4 else 1.0
    if opp_gain >= 5_000_000:
        return -5_000_000 + base
    penalty = opp_gain * w
    if level >= 5 and opp_act is not None:
        st3 = _simulate(st2, opp_act)
        if st3 is not None and st3.winner is None:
            follow, _ = _best_immediate(st3, side, True)
            if follow < 5_000_000:
                penalty -= follow * 0.35
    return base + (diff_after - diff_before) * 1.2 - penalty


def _pick(state, candidates, side, level):
    if not candidates:
        return None
    cfg = LEVEL_CFG[level]
    if level <= 3:
        if random.random() < cfg["rand"]:
            return random.choice(candidates)[0]
        scored = [(sc + random.uniform(-cfg["noise"], cfg["noise"]), act)
                  for act, sc, _ in candidates]
        scored.sort(key=lambda x: x[0], reverse=True)
        return scored[0][1]
    # 4~5 级：先按基础分取前若干名，再做前瞻评估
    ranked = sorted(candidates, key=lambda x: x[1], reverse=True)
    pool = ranked[:6]
    if len(ranked) > 6:
        # 基础分接近的并列候选也纳入，避免漏掉防守好棋
        cut = pool[-1][1] - 25
        for item in ranked[6:]:
            if item[1] >= cut and len(pool) < 12:
                pool.append(item)
    best_act, best_val = None, -1e18
    for act, base, _ in pool:
        val = _lookahead_score(state, act, base, side, level)
        if val > best_val:
            best_val = val
            best_act = act
    return best_act or ranked[0][0]


def choose_action(state, level=3):
    """根据难度等级选择 AI 动作；level 取 1~5"""
    try:
        level = max(1, min(5, int(level)))
    except Exception:
        level = 3
    side = state.turn

    # 1) 空中的棋子必须降落
    air = state.airborne_piece(side)
    if air is not None:
        lands = state.legal_landings()
        if lands:
            enemy = "black" if side == "white" else "white"
            target_p = None
            for p in state.pieces:
                if p["side"] == enemy and p["kind"] == "FLAG" and p["node"]:
                    target_p = p["node"]
            if target_p:
                lands.sort(key=lambda a: _dist(a, target_p))
            if level <= 2:
                return {"type": "land", "to": random.choice(lands)}
            if level == 3 and random.random() < 0.15:
                return {"type": "land", "to": random.choice(lands)}
            return {"type": "land", "to": lands[0]}
        return {"type": "stay"}

    # 2) 打完 5 炮：必须下炮台（不可待命）
    fc = state.forced_dismount(side)
    if fc is not None:
        cands = _gen_candidates(state, side, only_from=fc, include_stay=False)
        if cands:
            act = _pick(state, cands, side, level)
            if act:
                return act
        return {"type": "stay"}

    # 3) 炮台上的己方棋子：只需决定它的动作（开炮 / 下炮台 / 待命）
    for cid in list(state.shots.keys()):
        pc = state.piece_at(cid)
        if pc is None or pc["side"] != side:
            continue
        cands = _gen_candidates(state, side, only_from=cid, include_stay=True)
        act = _pick(state, cands, side, level)
        if act is not None:
            return act
        return {"type": "stay"}

    # 4) 地面棋子：所有走法 + 待命
    cands = _gen_candidates(state, side, only_from=None, include_stay=True)
    act = _pick(state, cands, side, level)
    return act if act is not None else {"type": "stay"}