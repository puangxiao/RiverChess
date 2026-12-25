# -*- coding: utf-8 -*-
"""规则引擎自测"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from engine import GameState


def place_side(st, side, mapping):
    for kind, node in mapping.items():
        ok, msg = st.apply({"type": "place", "kind": kind, "node": node})
        assert ok, (kind, node, msg)


def quick_play_state(white_map, black_map):
    s = GameState()
    # 需要放满 25 枚：用生成器批量摆
    def fill(side, custom, others):
        allowed = sorted(set(__import__("config").setup_allowed(side)))
        kinds = []
        for k, n in __import__("config").PIECE_COUNT.items():
            for _ in range(n):
                kinds.append(k)
        used = set(custom.values())
        free = [n for n in allowed if n not in used]
        seq = []
        remaining = list(kinds)
        # custom first
        for k, n in custom.items():
            ok, m = s.apply({"type": "place", "kind": k, "node": n})
            assert ok, (k, n, m)
            remaining.remove(k)
        for k in remaining:
            n = free.pop(0)
            ok, m = s.apply({"type": "place", "kind": k, "node": n})
            assert ok, (k, n, m)
    fill("white", white_map, None)
    assert s.apply({"type": "setup_done"})[0]
    fill("black", black_map, None)
    assert s.apply({"type": "setup_done"})[0], "black done"
    assert s.phase == "play" and s.turn == "white"
    return s


def test_setup_and_moves():
    s = quick_play_state({}, {})
    # 清掉指定位置，手动摆测试棋子
    def clear(node):
        p = s.piece_at(node)
        if p:
            p["node"] = None
    # 测公路：d2 是公路列，d2->d3 一步
    s.pieces = [p for p in s.pieces if False] + s.pieces  # no-op
    # 重构：清空棋盘重新摆
    s = GameState()
    # 直接伪造开局
    for p in s.pieces:
        p["node"] = None
    s.phase = "setup_white"
    # 手动指定棋子
    def put(side, kind, node, idx=0):
        cand = [p for p in s.pieces if p["side"] == side and p["kind"] == kind and p["node"] is None]
        cand[idx]["node"] = node
    put("white", "QUEEN", "d5")   # 位于 d 列(公路) 与 5 行(高速)
    put("white", "ROOK", "f2")    # f 列铁路, 2行公路
    put("white", "PAWN", "h9")    # 9行高速, h列高速
    put("white", "KING", "f1")
    put("black", "ROOK", "h5")
    put("black", "KING", "b4")
    s.phase = "play"; s.turn = "white"
    # 清理其他未摆棋子不算：但空场仍有大量 node None，airborne 检测会误判；所以用 alive 手工摆
    return s


def main():
    # 1. 布阵检查
    s = GameState()
    assert s.phase == "setup_white"
    ok, _ = s.apply({"type": "place", "kind": "PAWN", "node": "d8"})  # 大本营禁止
    assert not ok
    ok, _ = s.apply({"type": "place", "kind": "PAWN", "node": "b10"})  # 机场禁止
    assert not ok
    ok, _ = s.apply({"type": "place", "kind": "PAWN", "node": "c5"})   # 对方半区禁止
    assert not ok
    ok, _ = s.apply({"type": "place", "kind": "PAWN", "node": "f6"})   # 合法
    assert ok
    ok, _ = s.apply({"type": "unplace", "node": "f6"})
    assert ok
    print("setup placement ok")

    # 2. 用快速开局铺满双方
    s = quick_play_state({}, {})
    print("full setup ok, pieces:", len(s.pieces))

    # 3. 单测走法：手工摆放一枚后后测
    s2 = GameState()
    # 先全部布阵完成（用默认填充）
    import config
    def fill(side):
        allowed = sorted(config.setup_allowed(side))
        i = 0
        for k, n in config.PIECE_COUNT.items():
            for _ in range(n):
                # 跳过保留位
                while True:
                    node = allowed[i]; i += 1
                    if node not in RESERVED.get(side, set()):
                        break
                assert s2.apply({"type": "place", "kind": k, "node": node})[0]
    RESERVED = {"white": {"h9", "d5", "f2", "i10", "h5"}, "black": {"h5", "b4"}}
    # 由于保留位可能冲突，直接改用引擎状态清空重摆更简单
    s2 = GameState()
    for p in s2.pieces:
        p["node"] = "__tmp__"      # 占位避免 airborne 误判
    s2.phase = "play"; s2.turn = "white"
    def setp(side, kind, node, idx=0):
        cand = [p for p in s2.pieces if p["side"] == side and p["kind"] == kind and p["node"] == "__tmp__"]
        cand[idx]["node"] = node
        return cand[idx]
    setp("white", "QUEEN", "d5")     # d列公路 / 5行高速
    setp("white", "ROOK", "f2")      # f列铁路 / 2行公路
    setp("white", "ROOK", "f8")      # f列铁路：验证无限行进
    setp("white", "PAWN", "h9")      # h列高速 / 9行高速
    setp("white", "MINISTER", "a5")  # a列高铁（可沿高铁网转弯）
    setp("white", "KING", "f1")      # f列铁路 / 1行高铁
    setp("black", "ROOK", "h5")      # 高速线上（可被后吃）
    setp("black", "KING", "b4")
    setp("black", "FLAG", "e4")
    setp("black", "MINE", "f4")

    # 后 d5: 5行高速横向最多5格：a5? d->a 3格 合法；d5->e5 有敌? 无；吃黑车 h5 距离4格合法；向下一格到 d4(公路1格)
    dests = s2.legal_dests("d5")
    assert "c5" in dests and "b5" in dests and "d4" in dests and "d6" in dests, dests.keys()
    assert "a5" not in dests, "己方丞相在 a5 挡路"
    assert dests.get("h5") == "capture", dests.get("h5")
    assert "d1" not in dests, "d 列是公路只能走 1 格"
    print("queen moves ok:", len(dests))

    # 黑车 h5 在高速上：白后 d5 可吃
    # 白兵 h9: h列高速(5格) + 9行高速(5格)：不能吃 h5 车（兵只能吃兵/后/王）
    pd = s2.legal_dests("h9")
    assert "h11" in pd and "h10" in pd and "h6" in pd and "c9" in pd, pd.keys()
    assert "h5" not in pd, "兵不能吃车，应在 h6 被挡住"
    assert "d9" in pd and "b9" not in pd
    print("pawn highway 5 steps ok:", len(pd))

    # 丞相 a5 在 a 列高铁上：无限行进、一回合内可转弯
    md = s2.legal_dests("a5")
    assert "a11" in md and "a1" in md and "j11" in md and "j1" in md, md.keys()
    assert "e1" in md, "沿 a1 转弯进入第 1 行高铁"
    print("minister HSR turning BFS ok:", len(md))

    # 白车 f2 在铁路列 f：向上一路到 f10 无阻挡；向右 f2->? 2行公路只能 i? 横向是ROW_TYPE[2]=ROAD，可走1格 g2
    rd = s2.legal_dests("f2")
    assert rd.get("f3") == "move" and rd.get("f4") == "suicide", rd      # 前方 f4 是地雷
    assert rd.get("g2") == "move" and rd.get("e2") == "move", rd        # 第 2 行公路 1 格
    rd8 = s2.legal_dests("f8")
    assert "f11" in rd8 and "f5" in rd8 and rd8["f4"] == "suicide", rd8  # 铁路无限行进
    print("rail unlimited + road 1 step ok")

    # 王 f1：f列铁路 + 1行高铁，都可以走，但王不能上炮台
    kd = s2.legal_dests("f1")
    assert "e1" in kd or "g1" in kd, kd.keys()
    print("king moves ok")

    # 吃子等级断言
    assert not config.can_capture("KING", "PAWN")
    assert config.can_capture("PAWN", "QUEEN")
    assert config.can_capture("PAWN", "KING")
    assert not config.can_capture("PAWN", "ROOK")
    assert not config.can_capture("MINISTER", "QUEEN")
    assert config.can_capture("QUEEN", "QUEEN")
    print("capture rank ok")

    # 4. 铁路转向不允许：白车 f2 在 f 列铁路不能走到 f5 再转向（回合制生成就是直线，天然满足）
    # 5. 地雷同归于尽：白兵从 f5? 直接放一个白兵 f5 邻接 f4 地雷
    setp("white", "PAWN", "f5")
    # 但 f5 是高速行，f列铁路：可沿 f 走到 f4 (相邻一格)
    pd2 = s2.legal_dests("f5")
    assert pd2.get("f4") == "suicide", pd2.get("f4")
    ok, _ = s2.apply({"type": "move", "from": "f5", "to": "f4"})
    assert ok
    assert s2.piece_at("f4") is None and s2.piece_at("f5") is None
    print("mine suicide ok")

    # 6. 炮台：构造白后在 c4 上炮台 C0，开炮死亡区 a3..d6
    st = GameState()
    for p in st.pieces:
        p["node"] = "__tmp__"
    st.phase = "play"; st.turn = "white"
    def setp2(side, kind, node):
        cand = [p for p in st.pieces if p["side"] == side and p["kind"] == kind and p["node"] == "__tmp__"]
        cand[0]["node"] = node; return cand[0]
    setp2("white", "QUEEN", "c4")
    setp2("white", "KING", "a11")
    setp2("black", "KING", "j1")
    setp2("black", "ROOK", "b4")    # 死区内
    setp2("black", "ROOK", "a1")    # 死区外
    setp2("white", "PAWN", "c5")    # 死区内己方
    setp2("black", "PAWN", "d4")    # 死区内但位于"营"：免疫
    d = st.legal_dests("c4")
    assert d.get("C0") == "mount", d
    ok, msg = st.apply({"type": "move", "from": "c4", "to": "C0"})
    assert ok, msg
    assert st.turn == "black"
    ok, msg = st.apply({"type": "stay"})   # 黑方待命
    assert ok
    assert st.turn == "white" and st.can_fire("C0")
    ok, msg = st.apply({"type": "fire", "from": "C0"})
    assert ok, msg
    assert st.last_action["type"] == "fire" and st.last_action["from"] == "C0"
    assert st.last_action["shots_left"] == 4
    fire_victims = {(v["node"], v["kind"]) for v in st.last_action["victims"]}
    assert ("b4", "ROOK") in fire_victims and ("c5", "PAWN") in fire_victims
    assert all(v["node"] != "d4" for v in st.last_action["victims"]), "营内免疫不该出现在阵亡列表"
    assert st.piece_at("C0") is not None
    assert st.piece_at("b4") is None and st.piece_at("a1") is not None and st.piece_at("c5") is None
    assert st.piece_at("d4") is not None and st.piece_at("d4")["kind"] == "PAWN", "营内免疫炮火"
    assert st.shots["C0"] == 4
    ok, _ = st.apply({"type": "stay"}); assert ok   # 黑方待命
    assert st.turn == "white"
    # 棋子可下炮台
    ok, msg = st.apply({"type": "move", "from": "C0", "to": "b4"})
    assert ok, msg and st.piece_at("b4") is not None
    print("cannon mount/fire/dismount ok")

    # 7. 飞机：白后在 i10 起飞，下回合降落
    st2 = GameState()
    for p in st2.pieces:
        p["node"] = "__tmp__"
    st2.phase = "play"; st2.turn = "white"
    def s3(side, kind, node):
        cand = [p for p in st2.pieces if p["side"] == side and p["kind"] == kind and p["node"] == "__tmp__"]
        cand[0]["node"] = node; return cand[0]
    s3("white", "QUEEN", "i2")
    s3("white", "KING", "j11")
    s3("black", "KING", "a1")
    ok, msg = st2.apply({"type": "takeoff", "from": "i2"})
    assert ok, msg
    assert st2.last_action["type"] == "takeoff" and st2.last_action["from"] == "i2"
    assert st2.airborne_piece("black") is None
    assert st2.airborne_piece("white")["air_from"] == "i2"
    assert st2.turn == "black"
    ok, _ = st2.apply({"type": "stay"}); assert ok
    assert st2.turn == "white"
    lands = st2.legal_landings()
    assert set(lands) == set(config.ALL_AIRPORTS)
    ok, msg = st2.apply({"type": "land", "to": "b10"})
    assert ok, msg
    assert st2.last_action["type"] == "land" and st2.last_action["from"] == "i2" and st2.last_action["to"] == "b10"
    landed = st2.piece_at("b10")
    assert landed is not None and "air_from" not in landed and "air" not in landed
    print("airport takeoff/land ok")

    # 8. 旗
    st3 = GameState()
    for p in st3.pieces:
        p["node"] = "__tmp__"
    st3.phase = "play"; st3.turn = "white"
    def s4(side, kind, node):
        cand = [p for p in st3.pieces if p["side"] == side and p["kind"] == kind and p["node"] == "__tmp__"]
        cand[0]["node"] = node; return cand[0]
    s4("white", "QUEEN", "h4")
    s4("white", "KING", "a11"); s4("black", "KING", "a1"); s4("black", "FLAG", "h5")
    dd = st3.legal_dests("h4")
    assert dd.get("h5") == "flag", dd
    ok, msg = st3.apply({"type": "move", "from": "h4", "to": "h5"})
    assert ok and st3.winner == "white"
    assert st3.last_action["type"] == "move" and st3.last_action["result"] == "flag"
    assert st3.last_action["to"] == "h5" and st3.last_action["victims"][0]["kind"] == "FLAG"
    print("flag win ok")

    # 9. 移动炸弹：沿线路走；撞到敌方棋子同归于尽（不分等级）；撞旗获胜
    st5 = GameState()
    for p in st5.pieces:
        p["node"] = "__tmp__"
    st5.phase = "play"; st5.turn = "white"
    def s5(side, kind, node):
        cand = [p for p in st5.pieces if p["side"] == side and p["kind"] == kind and p["node"] == "__tmp__"]
        cand[0]["node"] = node; return cand[0]
    s5("white", "BOMB", "f3")        # f 列铁路：直线无限
    s5("white", "BOMB", "d5")        # 5 行高速：横向≤5格
    s5("white", "KING", "a11")
    s5("black", "QUEEN", "f7")
    s5("black", "KING", "j1")
    s5("black", "PAWN", "c5")
    s5("black", "ROOK", "a5")
    s5("black", "FLAG", "d4")        # 营？d4 是营：旗不在死区；此处只测炸弹撞旗
    bd = st5.legal_dests("f3")
    assert bd.get("f4") == "move" and bd.get("f7") == "suicide", bd   # 炸弹不能吃子，只能同归于尽
    assert "f8" not in bd, "撞到 f7 后停止"
    bd2 = st5.legal_dests("d5")
    assert bd2.get("c5") == "suicide" and bd2.get("e5") == "move" and "b5" not in bd2, bd2
    ok, msg = st5.apply({"type": "move", "from": "f3", "to": "f7"})
    assert ok and st5.piece_at("f3") is None and st5.piece_at("f7") is None
    assert st5.last_action["result"] == "suicide" and st5.last_action["self_died"] is True
    assert st5.last_action["victims"][0]["kind"] == "QUEEN"
    print("movable bomb ok")

    # 10. 炸弹不能拔旗：旗所在格对炸弹是阻挡，不可走上去
    st6 = GameState()
    for p in st6.pieces:
        p["node"] = "__tmp__"
    st6.phase = "play"; st6.turn = "white"
    def s6(side, kind, node):
        cand = [p for p in st6.pieces if p["side"] == side and p["kind"] == kind and p["node"] == "__tmp__"]
        cand[0]["node"] = node; return cand[0]
    s6("white", "BOMB", "f3")
    s6("white", "KING", "a11"); s6("black", "KING", "j1"); s6("black", "FLAG", "f5")
    bd6 = st6.legal_dests("f3")
    assert "f5" not in bd6 and "f4" in bd6 and "f6" not in bd6, bd6
    ok, _ = st6.apply({"type": "move", "from": "f3", "to": "f5"})
    assert not ok and st6.winner is None
    print("bomb cannot capture flag ok")

    # 11. 最后一步 / 动效元数据：普通移动、吃子、递增序号与序列化往返
    meta = GameState()
    for p in meta.pieces:
        p["node"] = "__tmp__"
    meta.phase = "play"; meta.turn = "white"
    def mput(side, kind, node):
        cand = [p for p in meta.pieces if p["side"] == side and p["kind"] == kind and p["node"] == "__tmp__"]
        cand[0]["node"] = node
        return cand[0]
    mput("white", "QUEEN", "d5")
    mput("white", "KING", "f1")
    mput("black", "ROOK", "h5")
    mput("black", "KING", "b4")
    assert meta.action_seq == 0 and meta.last_action is None
    ok, _ = meta.apply({"type": "move", "from": "d5", "to": "h5"})
    assert ok and meta.action_seq == 1
    la = meta.last_action
    assert la["seq"] == 1 and la["type"] == "move" and la["from"] == "d5" and la["to"] == "h5"
    assert la["kind"] == "QUEEN" and la["result"] == "capture" and la["self_died"] is False
    assert la["victims"] == [{"node": "h5", "side": "black", "kind": "ROOK"}], la["victims"]
    # 待命不改变最后一步标记，也不递增动效序号
    ok, _ = meta.apply({"type": "stay"})
    assert ok and meta.action_seq == 1 and meta.last_action["to"] == "h5"
    # 序列化往返保留最后一步信息（联机客户端据此播放同一动效）
    copied = GameState.from_dict(meta.to_dict())
    assert copied.action_seq == 1 and copied.last_action["result"] == "capture"
    assert copied.last_action["to"] == "h5"
    print("last action metadata ok")

    print("ALL ENGINE TESTS PASSED")


if __name__ == "__main__":
    main()