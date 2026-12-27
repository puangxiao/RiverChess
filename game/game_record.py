# -*- coding: utf-8 -*-
"""河岸风云 · 棋谱记录、回放重建、导出与本地存档（仅标准库）"""
import copy
import json
import os
import uuid
from datetime import datetime

from config import PIECE_CN, SIDE_CN

RECORD_FORMAT = "riverchess-record"
RECORD_VERSION = 1
MODE_CN = {
    "single": "单人模式 · 人机对战",
    "hotseat": "双人模式 · 同机对战",
    "host": "联机模式 · 主机（白方）",
    "client": "联机模式 · 客户端（黑方）",
    "tutorial": "新手教学",
}


def _now_text():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _result_text(state):
    logs = state.log[-8:] if state.log else []
    joined = "\n".join(logs)
    if state.winner == "draw":
        reason = "同意和棋" if "同意和棋" in joined else "同归于尽"
        return f"平局（{reason}）"
    if state.winner in ("white", "black"):
        if "认输" in joined:
            reason = "对方认输"
        elif "拔旗" in joined:
            reason = "拔旗获胜"
        elif "对局结束" in joined:
            reason = "击杀王"
        else:
            reason = "获胜"
        return f"{SIDE_CN[state.winner]}胜（{reason}）"
    return "进行中"


def build_record(state, mode="", ai_level=0):
    """从当前 GameState 生成可保存、可回放、可导出的棋谱字典。"""
    if state is None:
        return None
    mode = mode or ""
    return {
        "format": RECORD_FORMAT,
        "version": RECORD_VERSION,
        "created_at": _now_text(),
        "mode": mode,
        "mode_cn": MODE_CN.get(mode, mode or "对局"),
        "ai_level": int(ai_level or 0),
        "result": {
            "winner": state.winner,
            "text": _result_text(state),
        },
        "initial": copy.deepcopy(state.initial_state),
        "moves": [
            {"ply": h.get("ply", i + 1), "side": h.get("side"),
             "action": dict(h.get("action", {})), "text": h.get("text", "")}
            for i, h in enumerate(state.history)
        ],
        "final": {
            "turn": state.turn,
            "phase": state.phase,
            "log_tail": list(state.log[-12:]),
        },
    }


def _initial_game_state(initial):
    """由开局快照构造一个可继续 apply 的 GameState。"""
    from engine import GameState
    st = GameState()
    st.pieces = []
    for p in initial.get("pieces", []):
        q = {"id": p["id"], "side": p["side"], "kind": p["kind"],
             "node": p.get("node"), "safe_turns": int(p.get("safe_turns", 0))}
        if p.get("dead"):
            q["dead"] = True
        st.pieces.append(q)
    st.next_id = max([p["id"] for p in st.pieces] + [-1]) + 1
    st.phase = "play"
    st.turn = initial.get("turn", "white")
    st.winner = None
    st.shots = dict(initial.get("shots", {}))
    st.log = ["棋谱回放：初始局面"]
    st.action_seq = 0
    st.last_action = None
    st.initial_state = copy.deepcopy(initial)
    st.history = []
    return st


def rebuild_states(record):
    """根据棋谱的开局快照与每步动作，重建 [开局, 第1步后, ..., 终局] 的状态列表。"""
    if not record or not record.get("initial"):
        return []
    cur = _initial_game_state(record["initial"])
    states = [cur]
    for mv in record.get("moves", []):
        nxt = copy.deepcopy(cur)
        ok, msg = nxt.apply(dict(mv.get("action", {})))
        if not ok:
            # 棋谱损坏或版本不匹配时停止重建，保留此前可回放到的最远局面
            break
        states.append(nxt)
        cur = nxt
    return states


def _records_dir():
    override = os.environ.get("RIVERCHESS_RECORDS_DIR")
    if override:
        path = override
    else:
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
        path = os.path.join(base, "RiverChess", "records")
    os.makedirs(path, exist_ok=True)
    return path


def save_record_file(record, path):
    """保存可再次载入回放的 JSON 棋谱。"""
    folder = os.path.dirname(os.path.abspath(path))
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(record, f, ensure_ascii=False, indent=2)
    return path


def autosave_record(record):
    """对局结束时自动保存一份棋谱到本地记录目录。"""
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    mode = (record.get("mode") or "game").replace("/", "_")
    name = f"RiverChess_{stamp}_{mode}_{uuid.uuid4().hex[:6]}.json"
    return save_record_file(record, os.path.join(_records_dir(), name))


def load_record_file(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict) or data.get("format") != RECORD_FORMAT:
        raise ValueError("这不是河岸风云棋谱文件")
    return data


def list_saved_records(limit=8):
    """返回最近保存的棋谱摘要（按文件修改时间从新到旧）。"""
    folder = _records_dir()
    rows = []
    try:
        names = [n for n in os.listdir(folder) if n.lower().endswith(".json")]
    except OSError:
        return []
    entries = []
    for n in names:
        p = os.path.join(folder, n)
        try:
            entries.append((os.path.getmtime(p), p))
        except OSError:
            pass
    entries.sort(reverse=True)
    for mtime, p in entries[:max(1, int(limit))]:
        try:
            rec = load_record_file(p)
            rows.append({"path": p, "mtime": mtime, "record": rec})
        except Exception:
            continue
    return rows


def _initial_text(record):
    initial = record.get("initial") or {}
    pieces = initial.get("pieces", [])
    lines = []
    for side in ("white", "black"):
        groups = {}
        for p in pieces:
            if p.get("side") != side or not p.get("node"):
                continue
            groups.setdefault(PIECE_CN.get(p["kind"], p["kind"]), []).append(p["node"])
        parts = []
        for kind_cn, nodes in groups.items():
            label = f"{kind_cn}×{len(nodes)}" if len(nodes) > 1 else kind_cn
            parts.append(f"{label} {'、'.join(nodes)}")
        lines.append(f"{SIDE_CN[side]}：{'；'.join(parts) if parts else '（无）'}")
    return "\n".join(lines)


def record_to_score_text(record):
    """导出为可读的中文棋谱文本。"""
    meta = record.get("mode_cn") or record.get("mode") or "对局"
    ai_level = int(record.get("ai_level") or 0)
    if record.get("mode") == "single" and ai_level:
        meta += f"（难度 {ai_level} 级）"
    moves = record.get("moves", [])
    res = (record.get("result") or {}).get("text") or "进行中"
    lines = [
        "河岸风云 · 军旗 棋谱",
        "=" * 36,
        f"记录时间：{record.get('created_at', '')}",
        f"对局模式：{meta}",
        f"对局结果：{res}",
        f"总步数：{len(moves)} 步",
        "",
        "初始布阵（双方布阵完成后）",
        "-" * 36,
        record.get("initial") and _initial_text(record) or "（未保存初始布阵）",
        "",
        "行棋记法",
        "-" * 36,
    ]
    if not moves:
        lines.append("（本局尚未走出第一步）")
    for i, mv in enumerate(moves, 1):
        text = mv.get("text") or ""
        lines.append(f"{i:>3}. {text}")
    lines += [
        "",
        "=" * 36,
        "由 河岸风云 v1.4.0 生成 · 可在游戏内「棋谱复盘」中回放",
    ]
    return "\n".join(lines) + "\n"


def export_score_text(record, path):
    """导出可读棋谱 .txt（使用 UTF-8 BOM，方便 Windows 记事本打开）。"""
    folder = os.path.dirname(os.path.abspath(path))
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(path, "w", encoding="utf-8-sig") as f:
        f.write(record_to_score_text(record))
    return path