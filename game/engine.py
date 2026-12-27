# -*- coding: utf-8 -*-
"""河岸风云 · 规则引擎（与界面无关，可独立单测）"""
from collections import deque
from config import (COLS, ROWS, ROW_TYPE, COL_TYPE, CANNONS, CANNON_BY_ID, MAX_SHOTS,
                    GRID_INDEX, cannon_corners, death_zone, NODE_CANNON, FACILITY,
                    HQS, CAMPS, ALL_AIRPORTS, PIECE_COUNT, PIECE_CN, MOVABLE,
                    SIDE_CN, setup_allowed, can_capture, SAFE_ZONES, SAFE_MAX_TURNS)


class GameState:
    def __init__(self):
        self.pieces = []
        self.next_id = 0
        for side in ("white", "black"):
            for kind, cnt in PIECE_COUNT.items():
                for _ in range(cnt):
                    self.pieces.append({"id": self.next_id, "side": side,
                                        "kind": kind, "node": None, "safe_turns": 0})
                    self.next_id += 1
        self.phase = "setup_white"      # setup_white -> setup_black -> play -> over
        self.turn = "white"
        self.shots = {c["id"]: MAX_SHOTS for c in CANNONS}
        self.winner = None              # "white" / "black" / "draw"
        self.log = ["对局开始：请白方布阵（己方半区，不能放大本营、营、机场）。"]
        # 最近一次棋盘上的可见动作（走子/吃子/开炮/起降），供界面绘制“最后一步”和动画提示
        # 结构示例：{"seq": 1, "type": "move", "side": "white", "from": "d5", "to": "h5",
        #            "kind": "QUEEN", "result": "capture", "victims": [...]}
        self.action_seq = 0
        self.last_action = None
        # 棋谱记录：initial_state 保存双方布阵完成后的开局快照；history 保存此后每一步动作与文字记法
        self.initial_state = None
        self.history = []

    # ---------- 基础查询 ----------
    def piece_at(self, node):
        for p in self.pieces:
            if p["node"] == node:
                return p
        return None

    def side_pieces(self, side):
        return [p for p in self.pieces if p["side"] == side]

    def placed_count(self, side):
        return sum(1 for p in self.pieces if p["side"] == side and p["node"] is not None)

    def remaining_kinds(self, side):
        """布阵阶段：己方各兵种剩余可摆数量"""
        res = dict(PIECE_COUNT)
        for p in self.pieces:
            if p["side"] == side and p["node"] is not None:
                res[p["kind"]] -= 1
        return res

    def is_safe_zone(self, node, side=None):
        """node 是否为安全区（营；或 side 的己方大本营）。"""
        fac = FACILITY.get(node) if node else None
        if fac is None or fac[0] not in ("hq", "camp"):
            return False
        if fac[0] == "hq" and side is not None and fac[1] != side:
            return False
        return True

    def safe_turns_of(self, piece):
        return int(piece.get("safe_turns", 0))

    def safe_remaining(self, piece):
        """该棋子终身还能在安全区累计停留的回合数。"""
        return max(0, SAFE_MAX_TURNS - self.safe_turns_of(piece))

    def expired_safe_pieces(self, side=None):
        """当前方已用满 5 回合停留额度、仍留在安全区内的棋子。"""
        side = side or self.turn
        res = []
        for p in self.pieces:
            if p["side"] != side or p.get("dead"):
                continue
            node = p.get("node")
            if node and self.is_safe_zone(node, side) and self.safe_turns_of(p) >= SAFE_MAX_TURNS:
                res.append(p)
        return res

    def _safe_exit_dests(self, piece):
        """已用满 5 回合的棋子可离开安全区的落点（忽略安全区限制后的合法落点）。"""
        if not piece.get("node"):
            return {}
        raw = self.legal_dests(piece["node"], _raw=True)
        return {k: v for k, v in raw.items() if not self.is_safe_zone(k, piece["side"])}

    def must_exit_safe_now(self, side=None):
        """当前方是否有满 5 回合的棋子且此刻能离开安全区：必须优先移出该棋子。"""
        side = side or self.turn
        if self.phase != "play" or self.winner is not None:
            return []
        if self.airborne_piece(side) is not None or self.forced_dismount(side) is not None:
            return []
        expired = self.expired_safe_pieces(side)
        if not expired:
            return []
        for p in expired:
            if self._safe_exit_dests(p):
                return expired
        return []

    def airborne_piece(self, side):
        if self.phase != "play":
            return None
        for p in self.pieces:
            if p["side"] == side and p["node"] is None and p.get("air"):
                return p
        return None

    def setup_side(self):
        if self.phase == "setup_white":
            return "white"
        if self.phase == "setup_black":
            return "black"
        return None

    def add_log(self, text):
        self.log.append(text)
        if len(self.log) > 200:
            self.log = self.log[-200:]

    def _record_action(self, action):
        """记录最近一次棋盘可见动作，返回带递增序号的副本。"""
        self.action_seq += 1
        act = dict(action)
        act["seq"] = self.action_seq
        self.last_action = act
        return act

    def _capture_initial_state(self):
        """双方布阵完成后保存开局快照，供棋谱回放重建初始局面。"""
        self.initial_state = {
            "pieces": [{"id": p["id"], "side": p["side"], "kind": p["kind"],
                        "node": p["node"], "safe_turns": p.get("safe_turns", 0),
                        "dead": bool(p.get("dead", False))} for p in self.pieces],
            "shots": dict(self.shots),
            "turn": self.turn,
        }

    def _record_history(self, action, text, side=None):
        """把一步有效动作追加进棋谱历史；action 保持可重放的最小结构。"""
        self.history.append({
            "ply": len(self.history) + 1,
            "side": side or action.get("side") or self.turn,
            "action": {k: action[k] for k in
                       ("type", "from", "to", "kind", "side") if k in action},
            "text": text,
        })

    # ---------- 布阵 ----------
    def setup_place(self, kind, node):
        side = self.setup_side()
        if side is None or kind not in PIECE_COUNT:
            return False
        if node not in setup_allowed(side):
            return False
        if self.piece_at(node) is not None:
            return False
        if self.remaining_kinds(side)[kind] <= 0:
            return False
        for p in self.pieces:
            if p["side"] == side and p["kind"] == kind and p["node"] is None:
                p["node"] = node
                return True
        return False

    def setup_unplace(self, node):
        side = self.setup_side()
        if side is None:
            return False
        p = self.piece_at(node)
        if p and p["side"] == side:
            p["node"] = None
            return True
        return False

    def setup_done(self):
        side = self.setup_side()
        if side is None or self.placed_count(side) != 25:
            return False
        if side == "white":
            self.phase = "setup_black"
            self.add_log("白方布阵完成。请黑方布阵。")
        else:
            self.phase = "play"
            self.turn = "white"
            self.add_log("双方布阵完成，白方先手。")
            self._capture_initial_state()
        return True

    # ---------- 走法生成 ----------
    def _target_type(self, piece, nxt):
        """返回 (类型 或 None, 是否可继续穿过)"""
        occ = self.piece_at(nxt)
        fac = FACILITY.get(nxt)
        safe = fac is not None and fac[0] in ("hq", "camp")
        if occ is not None:
            if occ["side"] == piece["side"]:
                return None, False
            if safe:
                return None, False          # 安全区内的棋子不可被攻击
            k = occ["kind"]
            if piece["kind"] == "BOMB":
                if k == "FLAG":
                    return None, False      # 炸弹不能拔旗
                return "suicide", False     # 移动炸弹撞上任意敌方非旗棋子：同归于尽
            if k == "FLAG":
                return "flag", False
            if k in ("MINE", "BOMB"):
                return "suicide", False
            if can_capture(piece["kind"], k):
                return "capture", False
            return None, False
        if fac is not None and fac[0] == "hq" and fac[1] != piece["side"]:
            return None, False              # 敌方大本营不可进入
        if safe and int(piece.get("safe_turns", 0)) >= SAFE_MAX_TURNS:
            return None, False              # 安全区累计停留已满 5 回合，终身不能再进入
        return "move", True

    def _dests_from_cannon(self, node, piece):
        dests = {}
        for c in cannon_corners(node):
            occ = self.piece_at(c)
            if occ is None:
                dests[c] = "dismount"
            elif occ["side"] == piece["side"]:
                continue
            else:
                k = occ["kind"]
                if piece["kind"] == "BOMB":
                    if k == "FLAG":
                        continue            # 炸弹不能拔旗
                    dests[c] = "suicide"
                elif k == "FLAG":
                    dests[c] = "flag"
                elif k in ("MINE", "BOMB"):
                    dests[c] = "suicide"
                elif can_capture(piece["kind"], k):
                    dests[c] = "capture"
        return dests

    def legal_dests(self, node, _raw=False):
        """返回 {目标格: 类型}，类型: move/capture/suicide/flag/mount/dismount"""
        if self.phase != "play" or self.winner is not None:
            return {}
        p = self.piece_at(node)
        if p is None or p["side"] != self.turn:
            return {}
        if self.airborne_piece(self.turn) is not None:
            return {}                       # 机上的棋子必须先降落
        fc = self.forced_dismount(self.turn)
        if fc is not None and node != fc:
            return {}                       # 5 炮打完，必须下炮台
        must = [] if _raw else self.must_exit_safe_now(self.turn)
        if must and node not in {q["node"] for q in must}:
            return {}                       # 安全区停留已满 5 回合，必须先移出
        if node in CANNON_BY_ID:
            if p["kind"] not in MOVABLE:
                return {}
            dests = self._dests_from_cannon(node, p)
            return dests
        if p["kind"] not in MOVABLE:
            return {}
        ci, ri = GRID_INDEX[node]
        r = ROWS[ri]
        c = COLS[ci]
        dests = {}

        # 1) 公路 / 高速公路 / 铁路：直线，不转弯
        for axis, t in (("h", ROW_TYPE[r]), ("v", COL_TYPE[c])):
            if t == "HSR":
                continue
            limit = {"ROAD": 1, "HWY": 5, "RAIL": 99}[t]
            for d in (-1, 1):
                for step in range(limit):
                    if axis == "h":
                        ni = ci + d * (step + 1)
                        if not (0 <= ni < len(COLS)):
                            break
                        nxt = f"{COLS[ni]}{r}"
                    else:
                        nj = ri + d * (step + 1)
                        if not (0 <= nj < len(ROWS)):
                            break
                        nxt = f"{c}{ROWS[nj]}"
                    typ, can_cont = self._target_type(p, nxt)
                    if typ:
                        dests[nxt] = typ
                    if not can_cont:
                        break

        # 2) 高速铁路：无限行进，可转弯（沿高铁线做 BFS）
        visited = {node}
        q = deque([node])
        while q:
            cur = q.popleft()
            cci, cri = GRID_INDEX[cur]
            cc, cr = COLS[cci], ROWS[cri]
            nbs = []
            if ROW_TYPE[cr] == "HSR":
                if cci > 0:
                    nbs.append(f"{COLS[cci - 1]}{cr}")
                if cci < len(COLS) - 1:
                    nbs.append(f"{COLS[cci + 1]}{cr}")
            if COL_TYPE[cc] == "HSR":
                if cri > 0:
                    nbs.append(f"{cc}{ROWS[cri - 1]}")
                if cri < len(ROWS) - 1:
                    nbs.append(f"{cc}{ROWS[cri + 1]}")
            for nb in nbs:
                if nb in visited:
                    continue
                visited.add(nb)
                typ, can_cont = self._target_type(p, nb)
                if typ:
                    dests[nb] = typ
                if can_cont:
                    q.append(nb)

        # 3) 上炮台山：从四角上，占整个回合（王不能上）
        if node in NODE_CANNON and p["kind"] != "KING":
            cid = NODE_CANNON[node]
            if self.piece_at(cid) is None:
                dests[cid] = "mount"
        if must and node in {q["node"] for q in must}:
            dests = {k: v for k, v in dests.items() if not self.is_safe_zone(k, p["side"])}
        return dests

    def forced_dismount(self, side=None):
        """若当前方有打完 5 炮的炮台棋子，返回该炮台 id（必须下炮台）"""
        side = side or self.turn
        for cid, left in self.shots.items():
            pc = self.piece_at(cid)
            if pc is not None and pc["side"] == side and left == 0 and pc["kind"] in MOVABLE:
                if self._dests_from_cannon(cid, pc):
                    return cid
        return None

    def can_fire(self, cid):
        if self.phase != "play" or self.winner is not None:
            return False
        if self.airborne_piece(self.turn) is not None:
            return False
        if self.forced_dismount(self.turn) is not None:
            return False
        if self.must_exit_safe_now(self.turn) or self.expired_safe_pieces(self.turn):
            return False
        p = self.piece_at(cid)
        return (p is not None and p["side"] == self.turn and cid in self.shots
                and self.shots[cid] > 0)

    def can_takeoff(self, node):
        if self.phase != "play" or self.winner is not None:
            return False
        if self.airborne_piece(self.turn) is not None:
            return False
        if self.forced_dismount(self.turn) is not None:
            return False
        if self.must_exit_safe_now(self.turn) or self.expired_safe_pieces(self.turn):
            return False
        p = self.piece_at(node)
        return (p is not None and p["side"] == self.turn and node in ALL_AIRPORTS
                and p["kind"] in MOVABLE and p["kind"] != "KING")

    def legal_landings(self):
        """当前回合方可降落的机场（空机场）"""
        if self.phase != "play" or self.airborne_piece(self.turn) is None:
            return []
        return [a for a in ALL_AIRPORTS if self.piece_at(a) is None]

    # ---------- 执行动作 ----------
    def _check_kings(self):
        has_w = any(p["kind"] == "KING" and p["node"] is not None for p in self.pieces if p["side"] == "white")
        has_b = any(p["kind"] == "KING" and p["node"] is not None for p in self.pieces if p["side"] == "black")
        if has_w and has_b:
            return None
        if has_w and not has_b:
            return "white"
        if has_b and not has_w:
            return "black"
        return "draw"

    def _end_turn(self):
        w = self._check_kings()
        if w:
            self.winner = w
            self.phase = "over"
            self.add_log("对局结束：" + ("白方胜" if w == "white" else "黑方胜" if w == "black" else "双方同归于尽"))
            return
        # 安全区停留计数：己方回合结束时仍在大本营/营内的己方棋子累计 +1（终身累计，封顶 5）
        for p in self.pieces:
            if p["side"] != self.turn or p.get("dead"):
                continue
            node = p.get("node")
            if not node or not self.is_safe_zone(node, self.turn):
                continue
            cur = self.safe_turns_of(p)
            if cur < SAFE_MAX_TURNS:
                p["safe_turns"] = cur + 1
                if cur + 1 == SAFE_MAX_TURNS:
                    fac = FACILITY.get(node)
                    zone_cn = "大本营" if fac and fac[0] == "hq" else "营"
                    self.add_log(f"{SIDE_CN[self.turn]} {PIECE_CN[p['kind']]} 在{zone_cn}已累计停留 "
                                 f"{SAFE_MAX_TURNS} 回合，下回合必须离开安全区")
            else:
                p["safe_turns"] = SAFE_MAX_TURNS
        self.turn = "black" if self.turn == "white" else "white"

    def end_by_surrender(self, side):
        """对方同意认输后，由 resign 的一方判负（不要求必须轮到该方）。"""
        if self.phase == "over":
            return False, "对局已结束"
        if self.phase not in ("play",):
            return False, "布阵阶段不能认输"
        if side not in ("white", "black"):
            return False, "无效阵营"
        self.winner = "black" if side == "white" else "white"
        self.phase = "over"
        self.add_log(f"{SIDE_CN[side]}认输，{SIDE_CN[self.winner]}胜")
        self._record_history({"type": "surrender", "side": side}, self.log[-1], side)
        return True, "认输"

    def end_by_draw(self):
        """双方同意求和后立即判平局。"""
        if self.phase == "over":
            return False, "对局已结束"
        if self.phase != "play":
            return False, "对局尚未开始"
        self.winner = "draw"
        self.phase = "over"
        self.add_log("双方同意和棋，平局")
        self._record_history({"type": "draw", "side": "both"}, self.log[-1], "both")
        return True, "和棋"

    def _remove(self, piece):
        piece["node"] = None
        piece["dead"] = True   # dead 标记与"未落子/空中"区分

    def alive_at(self, node):
        for p in self.pieces:
            if p["node"] == node and not p.get("dead"):
                return p
        return None

    def apply(self, action):
        """执行动作，返回 (ok, message)"""
        t = action.get("type")
        if self.phase == "over":
            return False, "对局已结束"

        # ---- 布阵动作 ----
        if self.phase in ("setup_white", "setup_black"):
            if t == "place":
                if self.setup_place(action["kind"], action["node"]):
                    return True, f"{SIDE_CN[self.setup_side()]}布阵：{PIECE_CN[action['kind']]} → {action['node']}"
                return False, "此处不可放置"
            if t == "unplace":
                if self.setup_unplace(action["node"]):
                    return True, "撤销布阵"
                return False, "无法撤销"
            if t == "setup_done":
                if self.setup_done():
                    return True, "布阵完成"
                return False, "还有棋子未摆放（需放满 25 枚）"
            return False, "布阵阶段只能摆放棋子"

        if t == "surrender":
            return self.end_by_surrender(self.turn)
        if t == "draw":
            return self.end_by_draw()

        side = self.turn

        if t == "stay":
            if self.airborne_piece(side) is not None:
                return False, "空中的棋子必须先降落"
            if self.forced_dismount(side) is not None:
                return False, "5 炮已打完，必须下炮台"
            if self.expired_safe_pieces(side):
                return False, "安全区棋子已满5回合，必须先离开安全区（出口被堵请先移开挡路棋子）"
            self.add_log(f"{SIDE_CN[side]} 原地待命")
            self._record_history({"type": "stay"}, self.log[-1], side)
            self._end_turn()
            return True, "待命"

        if t == "takeoff":
            node = action["from"]
            if self.expired_safe_pieces(side):
                return False, "安全区棋子已满5回合，必须先离开安全区（出口被堵请先移开挡路棋子）"
            if not self.can_takeoff(node):
                return False, "不能起飞"
            p = self.alive_at(node)
            kind = p["kind"]
            p["node"] = None
            p["air"] = True
            p["air_from"] = node
            self.add_log(f"{SIDE_CN[side]} {PIECE_CN[kind]} 在 {node} 起飞")
            self._record_action({"type": "takeoff", "side": side, "from": node, "to": None,
                                 "kind": kind, "result": "takeoff", "victims": []})
            self._record_history({"type": "takeoff", "from": node, "kind": kind}, self.log[-1], side)
            self._end_turn()
            return True, "起飞成功，下回合必须选择机场降落"

        if t == "land":
            air = self.airborne_piece(side)
            if air is None:
                return False, "没有在空中的棋子"
            node = action["to"]
            if node not in self.legal_landings():
                return False, "该机场不可降落"
            kind = air["kind"]
            origin = air.get("air_from")
            air["node"] = node
            air.pop("air", None)
            air.pop("air_from", None)
            self.add_log(f"{SIDE_CN[side]} {PIECE_CN[kind]} 降落于 {node}")
            self._record_action({"type": "land", "side": side, "from": origin, "to": node,
                                 "kind": kind, "result": "land", "victims": []})
            self._record_history({"type": "land", "from": origin, "to": node, "kind": kind},
                                 self.log[-1], side)
            self._end_turn()
            return True, "降落成功"

        if t == "fire":
            cid = action["from"]
            if self.expired_safe_pieces(side):
                return False, "安全区棋子已满5回合，必须先离开安全区（出口被堵请先移开挡路棋子）"
            if not self.can_fire(cid):
                return False, "无法开火"
            p = self.piece_at(cid)
            killed = []
            victims = []
            for n in death_zone(cid):
                q = self.piece_at(n)
                if q is None or q is p:
                    continue
                fac = FACILITY.get(n)
                if fac is not None and fac[0] in ("hq", "camp"):
                    continue                      # 大本营、营内免疫
                if q["kind"] == "FLAG":
                    continue                      # 旗不被炮火摧毁
                killed.append(q)
                victims.append({"node": n, "side": q["side"], "kind": q["kind"]})
            for q in killed:
                self._remove(q)
            self.shots[cid] -= 1
            names = "、".join(f"{SIDE_CN[q['side']]}{PIECE_CN[q['kind']]}" for q in killed) or "无"
            self.add_log(f"{SIDE_CN[side]} {cid} 炮台开火（剩 {self.shots[cid]} 炮）：阵亡 {names}")
            fire_log = self.log[-1]
            if self.shots[cid] == 0:
                self.add_log(f"{cid} 炮台 5 炮打完，棋子下回合必须下炮台")
            self._record_action({"type": "fire", "side": side, "from": cid, "to": cid,
                                 "kind": p["kind"], "result": "fire",
                                 "shots_left": self.shots[cid], "victims": victims})
            self._record_history({"type": "fire", "from": cid, "kind": p["kind"]}, fire_log, side)
            self._end_turn()
            return True, "开炮完成"

        if t == "move":
            src, dst = action["from"], action["to"]
            p = self.piece_at(src)
            if p is None or p["side"] != side:
                return False, "这不是你的棋子"
            must = self.must_exit_safe_now(side)
            if must:
                if src not in {q["node"] for q in must}:
                    return False, "有棋子安全区已满5回合，必须先将其移出安全区"
                if self.is_safe_zone(dst, side):
                    return False, "该棋子安全区已满5回合，必须离开安全区"
            if (self.is_safe_zone(dst, p["side"])
                    and self.safe_turns_of(p) >= SAFE_MAX_TURNS):
                return False, "该棋子安全区停留已满5回合，终身不能再进入"
            dests = self.legal_dests(src)
            if dst not in dests:
                return False, "不合法走法"
            typ = dests[dst]
            target = self.piece_at(dst)
            src_cn = PIECE_CN[p["kind"]]
            kind = p["kind"]
            victims = []
            self_died = False

            if typ in ("move", "mount", "dismount"):
                p["node"] = dst
                verb = {"move": "走到", "mount": "登上炮台", "dismount": "走下炮台"}[typ]
                self.add_log(f"{SIDE_CN[side]} {src_cn} {src} → {dst} {verb}")
            elif typ == "capture":
                victims.append({"node": dst, "side": target["side"], "kind": target["kind"]})
                self._remove(target)
                p["node"] = dst
                self.add_log(f"{SIDE_CN[side]} {src_cn} {src} → {dst} 吃掉 {SIDE_CN[target['side']]} {PIECE_CN[target['kind']]}")
            elif typ == "suicide":
                tk = target["kind"]
                victims.append({"node": dst, "side": target["side"], "kind": target["kind"]})
                self_died = True
                self._remove(target)
                self._remove(p)
                self.add_log(f"{SIDE_CN[side]} {src_cn} {src} 碰 {SIDE_CN[target['side']]} {PIECE_CN[tk]} {dst}，同归于尽")
            elif typ == "flag":
                victims.append({"node": dst, "side": target["side"], "kind": target["kind"]})
                self._remove(target)
                p["node"] = dst
                self.winner = side
                self.phase = "over"
                self.add_log(f"{SIDE_CN[side]} {src_cn} 走到 {dst}，拔旗！{SIDE_CN[side]}胜！")
                self._record_action({"type": "move", "side": side, "from": src, "to": dst,
                                     "kind": kind, "result": "flag", "victims": victims,
                                     "self_died": False})
                self._record_history({"type": "move", "from": src, "to": dst, "kind": kind},
                                     self.log[-1], side)
                return True, "拔旗获胜"

            self._record_action({"type": "move", "side": side, "from": src, "to": dst,
                                 "kind": kind, "result": typ, "victims": victims,
                                 "self_died": self_died})
            self._record_history({"type": "move", "from": src, "to": dst, "kind": kind},
                                 self.log[-1], side)
            self._end_turn()
            return True, "移动完成"

        return False, "未知动作"

    # ---------- 序列化 ----------
    def to_dict(self):
        return {
            "pieces": [dict(p) for p in self.pieces],
            "phase": self.phase,
            "turn": self.turn,
            "shots": dict(self.shots),
            "winner": self.winner,
            "log": self.log[-60:],
            "action_seq": self.action_seq,
            "last_action": self.last_action,
            "initial_state": self.initial_state,
            "history": [
                {"ply": h["ply"], "side": h["side"],
                 "action": dict(h["action"]), "text": h["text"]}
                for h in self.history
            ],
        }

    @classmethod
    def from_dict(cls, d):
        s = cls.__new__(cls)
        s.pieces = [dict(p) for p in d["pieces"]]
        for p in s.pieces:
            p.setdefault("safe_turns", 0)
        s.next_id = max([p["id"] for p in s.pieces] + [-1]) + 1
        s.phase = d["phase"]
        s.turn = d["turn"]
        s.shots = dict(d["shots"])
        s.winner = d["winner"]
        s.log = list(d.get("log", []))
        s.action_seq = d.get("action_seq", 0)
        s.last_action = d.get("last_action")
        s.initial_state = d.get("initial_state")
        s.history = [
            {"ply": h.get("ply", i + 1), "side": h.get("side"),
             "action": dict(h.get("action", {})), "text": h.get("text", "")}
            for i, h in enumerate(d.get("history", []))
        ]
        return s