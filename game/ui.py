# -*- coding: utf-8 -*-
"""河岸风云 · pygame 图形界面（主菜单 / 布阵 / 对弈 / 联机）"""
import os
import sys
import time
import math
import random
import webbrowser
import pygame

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import (COLS, ROWS, ROW_TYPE, COL_TYPE, CANNONS, CANNON_BY_ID, MAX_SHOTS,
                    GRID_INDEX, cannon_corners, death_zone, NODE_CANNON, FACILITY,
                    PIECE_COUNT, PIECE_CN, PIECE_GLYPH, SIDE_CN, MOVABLE,
                    setup_allowed, ALL_AIRPORTS, SAFE_MAX_TURNS)
from engine import GameState
import ai as ai_mod
import tutorial as tutorial_mod
import game_record as record_mod
from net import NetSession, local_ip

SW, SH = 1180, 860
BX0, BY0, CELL = 86, 82, 60
SX = 706


def X(col):
    return BX0 + COLS.index(col) * CELL


def Y(r):
    return BY0 + (11 - r) * CELL


def node_xy(node):
    if node in CANNON_BY_ID:
        c = CANNON_BY_ID[node]
        cx = (X(c["cols"][0]) + X(c["cols"][1])) // 2
        cy = (Y(c["rows"][0]) + Y(c["rows"][1])) // 2
        return cx, cy
    return X(node[0]), Y(int(node[1:]))


FONT_CANDIDATES = [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\msyhbd.ttc",
                   r"C:\Windows\Fonts\simhei.ttf", r"C:\Windows\Fonts\simsun.ttc"]
FONT_B = r"C:\Windows\Fonts\msyhbd.ttc"

# ===== v1.3.0 极简暖纸配色：更少的装饰、更清楚的层级 =====
C_BG = (245, 243, 238)          # 暖纸色背景
C_PANEL = (249, 248, 244)
C_CARD = (255, 254, 251)        # 卡片白
C_TEXT = (28, 36, 35)           # 墨色正文
C_SUB = (112, 116, 110)         # 暖灰次要文字
C_LINE = (223, 220, 213)        # 发丝分割线
C_ACCENT = (35, 84, 78)         # 墨绿主强调色
C_ACCENT_SOFT = (229, 240, 236)
C_ACCENT_LINE = (148, 181, 172)
C_SHADOW = (231, 228, 220)      # 极浅投影
C_TERRA = (178, 86, 65)         # 陶土红（警示/危险）
C_GOLD = (202, 158, 72)
C_DISABLED = (237, 234, 227)
C_DISABLED_TXT = (158, 154, 146)
C_INK_SOFT = (67, 78, 76)       # 次级墨色
C_SAND = (248, 244, 235)        # 米白浅底

# 对弈提示 / 动效配色（与暖白、墨绿、陶土红主色协调）
C_LAST = (198, 148, 50)         # 最后一步：暖金
C_LAST_TAG = (162, 118, 38)     # 最后一步小标签
C_MOVE_HINT = (54, 142, 104)    # 合法移动：绿
C_CAPTURE_HINT = (194, 64, 52)  # 吃子：红
C_SUICIDE_HINT = (208, 126, 44) # 同归于尽：橙
C_FLAG_HINT = (144, 92, 170)    # 拔旗：紫
C_CANNON_HINT = (68, 126, 162)  # 上下炮台：蓝
C_AIR = (68, 142, 180)          # 飞机 / 机场：天蓝


INIT_W, INIT_H = 900, 656      # 初始窗口尺寸（逻辑画面 1180x860 等比缩小显示，可随时拉伸/最大化）

# 免费组网工具（第三方官方页面；游戏不内置、不代装，由用户自行下载并同意其协议）
NET_TOOL_NAME = "贝锐蒲公英客户端"
NET_DOWNLOAD_URL = "https://pgy.oray.com/download"
NET_TUTORIAL_URL = "https://pgy.oray.com/news/55545.html"
NET_FW_COMMAND = ('New-NetFirewallRule -DisplayName "RiverChess 50007" -Direction Inbound '
                  '-Protocol TCP -LocalPort 50007 -Action Allow')
NET_GUIDE_STEPS = [
    ("1", "下载并安装客户端",
     "点击右侧“打开官方下载页”，下载 Windows 版贝锐蒲公英客户端；\n运行安装包，自行勾选同意协议并完成安装。"),
    ("2", "两台电脑登录同一个账号",
     "两台电脑都打开蒲公英客户端，注册并登录同一个贝锐账号；\n首次登录会自动创建默认网络。"),
    ("3", "加入同一网络并记下虚拟 IP",
     "在客户端确认两台电脑在同一网络，记下主机的“虚拟 IP”。\n常见地址如 10.x.x.x 或 172.x.x.x。"),
    ("4", "回到游戏输入虚拟 IP 联机",
     "主机先建房间，客户端输入主机虚拟 IP（可带端口）。\n若连不上，用下方命令放行 50007 端口。"),
]

# 电脑“思考”时长（秒）：3~8 级先展示思考状态再行动，等级越高思考越久
AI_THINK_TIME = {1: 0.35, 2: 0.55, 3: 1.3, 4: 2.0, 5: 2.8, 6: 3.0, 7: 3.5, 8: 4.0}

# 对局请求（重开 / 求和 / 认输）均需对方同意
REQUEST_CN = {"restart": "重开", "surrender": "认输", "draw": "求和"}


class App:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("河岸风云 · 军旗（窗口可拖动、可拉伸放大）")
        self.window = pygame.display.set_mode((INIT_W, INIT_H), pygame.RESIZABLE)
        self.window_size = self.window.get_size()
        self.screen = pygame.Surface((SW, SH))
        self.mouse_pos = (0, 0)
        self.clock = pygame.time.Clock()
        self._load_fonts()
        self.scene = "menu"
        self.mode = None
        self.state = None
        self.local_side = None      # single/host=white, client=black, hotseat=None(双方)
        self.selected = None
        self.dests = {}
        self.setup_kind = "QUEEN"
        self.message = ""
        self.buttons = []
        self.net = None
        self.net_status = ""
        self.ai_next_time = 0.0
        self.ai_thinking = False    # 电脑是否正处于“思考”阶段（3~8 级先思考再落子）
        self.ai_level = 3           # 人机难度 1~8（开局前选择）
        self.awaiting = False
        self.pending_request = None  # 待处理的 重开/求和/认输 请求：{kind, from, outgoing}
        self.running = True
        self.menu_buttons = []
        self.guide_return = "menu"
        self.guide_note = ""
        # 新手交互教学
        self.tut_level = tutorial_mod.DEFAULT_LEVEL
        self.tut_steps = tutorial_mod.get_steps(self.tut_level)
        self.tut_index = 0
        self.tut_stage = 0
        self.tut_done = False
        self.tut_finished = False
        self.tut_feedback = ""
        self.tut_feedback_kind = "idle"
        # 最后一步标记与吃子 / 开炮 / 飞机动效
        self.effects = []
        self.last_seen_seq = 0
        self.ov_hint = pygame.Surface((SW, SH), pygame.SRCALPHA)
        self.ov_fx = pygame.Surface((SW, SH), pygame.SRCALPHA)
        # v1.4.0 棋谱记录 / 复盘
        self.record_saved = False
        self.record_save_path = ""
        self.record_rows = []
        self.replay_record = None
        self.replay_states = []
        self.replay_index = 0
        self.replay_playing = False
        self.replay_next_time = 0.0
        self.replay_notice = ""
        self.replay_return = "records"
        self.replay_backup = None
        # v1.4.1 全键盘操作与快捷键指引
        self.show_shortcuts = False
        self.shortcut_panel_rect = None
        self.shortcut_close_rect = None
        self.kb_cursor = None

    def _load_fonts(self):
        path = next((p for p in FONT_CANDIDATES if os.path.exists(p)), None)
        bpath = FONT_B if os.path.exists(FONT_B) else path
        def f(size, bold=False):
            if path is None:
                return pygame.font.Font(None, size + 4)
            return pygame.font.Font(bpath if bold else path, size)
        self.f_title = f(44, True)
        self.f_h1 = f(28, True)
        self.f_h2 = f(22, True)
        self.f_body = f(19)
        self.f_small = f(16)
        self.f_tiny = f(13)
        self.f_piece = f(26, True)
        self.f_glyph = f(20, True)
        self.f_big = f(32, True)
        self.f_label = f(15, True)

    def card(self, rect, fill=None, border=None, radius=16, shadow=True, width=1):
        """极简卡片：至多一层极浅投影 + 细描边，避免页面显得厚重。"""
        s = self.screen
        r = pygame.Rect(rect)
        if shadow:
            pygame.draw.rect(s, C_SHADOW, (r.x + 1, r.y + 3, r.w - 2, r.h - 1), border_radius=radius)
        pygame.draw.rect(s, fill or C_CARD, r, border_radius=radius)
        if border is not None and width > 0:
            pygame.draw.rect(s, border, r, width=width, border_radius=radius)

    # ================= 通用绘制 =================
    def text(self, s, font, color, x, y, center=False, right=False):
        img = font.render(s, True, color)
        r = img.get_rect()
        if center:
            r.midtop = (x, y)
        elif right:
            r.topright = (x, y)
        else:
            r.topleft = (x, y)
        self.screen.blit(img, r)
        return r

    def fit_text(self, s, font, width):
        if font.size(s)[0] <= width:
            return s
        out = ""
        for ch in s:
            if font.size(out + ch + "…")[0] > width:
                break
            out += ch
        return out + "…"

    def draw_wrapped(self, s, font, color, x, y, width, line_h):
        cur = ""
        for ch in s:
            if ch == "\n":
                self.text(cur, font, color, x, y)
                y += line_h
                cur = ""
                continue
            if font.size(cur + ch)[0] > width and cur:
                self.text(cur, font, color, x, y)
                y += line_h
                cur = ch
            else:
                cur += ch
        if cur:
            self.text(cur, font, color, x, y)
            y += line_h
        return y

    def wrapped_line_count(self, s, font, width):
        """估算文字按宽度折行后的行数（与 draw_wrapped 规则一致）。"""
        lines, cur = 1, ""
        for ch in s:
            if ch == "\n":
                lines += 1
                cur = ""
                continue
            if font.size(cur + ch)[0] > width and cur:
                lines += 1
                cur = ch
            else:
                cur += ch
        return lines

    def wrapped_height(self, s, font, width, line_h):
        return self.wrapped_line_count(s, font, width) * line_h

    def _soft_palette(self, tone):
        """浅底按钮的配色：accent 主操作 / terra 警示 / neutral 次要。"""
        if tone == "terra":
            return (251, 241, 237), (245, 227, 220), (223, 179, 166), C_TERRA, (154, 73, 55), (132, 58, 43)
        if tone == "neutral":
            return C_CARD, C_SAND, C_LINE, (190, 186, 177), C_SUB, C_TEXT
        return C_ACCENT_SOFT, (217, 232, 226), C_ACCENT_LINE, C_ACCENT, C_ACCENT, C_ACCENT

    def add_button(self, key, rect, label, enabled=True, color=None,
                   text_color=(255, 254, 251), font=None):
        """主按钮：低饱和实心圆角，悬停只轻微提亮。"""
        rect = pygame.Rect(rect)
        self.buttons.append((rect, key, enabled))
        font = font or self.f_body
        color = color or C_ACCENT
        if enabled:
            hover = rect.collidepoint(self.mouse_pos)
            col = tuple(min(255, c + 10) for c in color) if hover else color
            pygame.draw.rect(self.screen, col, rect, border_radius=12)
            txt_col = text_color
        else:
            pygame.draw.rect(self.screen, C_DISABLED, rect, border_radius=12)
            txt_col = C_DISABLED_TXT
        img = font.render(label, True, txt_col)
        self.screen.blit(img, img.get_rect(center=rect.center))

    def draw_soft_button(self, rect, label, font=None, enabled=True, tone="accent"):
        rect = pygame.Rect(rect)
        font = font or self.f_small
        if not enabled:
            pygame.draw.rect(self.screen, C_DISABLED, rect, border_radius=11)
            txt_col = C_DISABLED_TXT
        else:
            bg, hover_bg, edge, hover_edge, txt_col, hover_txt = self._soft_palette(tone)
            hover = rect.collidepoint(self.mouse_pos)
            pygame.draw.rect(self.screen, hover_bg if hover else bg, rect, border_radius=11)
            pygame.draw.rect(self.screen, hover_edge if hover else edge, rect, width=1, border_radius=11)
            txt_col = hover_txt if hover else txt_col
        img = font.render(label, True, txt_col)
        self.screen.blit(img, img.get_rect(center=rect.center))

    def add_soft_button(self, key, rect, label, enabled=True, font=None, tone="accent"):
        """浅底细描边按钮：与暖纸 / 墨绿页面协调，适合次级入口。"""
        rect = pygame.Rect(rect)
        self.buttons.append((rect, key, enabled))
        self.draw_soft_button(rect, label, font=font, enabled=enabled, tone=tone)

    def add_soft_option(self, key, rect, label, font=None):
        """教学判断选项：浅底细描边，可自动折成两行并上下居中。"""
        rect = pygame.Rect(rect)
        self.buttons.append((rect, key, True))
        font = font or self.f_small
        hover = rect.collidepoint(self.mouse_pos)
        bg, hover_bg, edge, hover_edge, txt_col, _ = self._soft_palette("accent")
        pygame.draw.rect(self.screen, hover_bg if hover else bg, rect, border_radius=11)
        pygame.draw.rect(self.screen, hover_edge if hover else edge, rect, width=1, border_radius=11)
        text_w = rect.w - 28
        lines, cur = [], ""
        for ch in label:
            if font.size(cur + ch)[0] > text_w and cur:
                lines.append(cur)
                cur = ch
            else:
                cur += ch
        if cur:
            lines.append(cur)
        line_h = 21
        ty = rect.y + (rect.h - len(lines) * line_h) // 2
        for line in lines:
            img = font.render(line, True, txt_col)
            r = img.get_rect()
            r.midtop = (rect.centerx, ty)
            self.screen.blit(img, r)
            ty += line_h

    def draw_mode_icon(self, cx, cy, key, color=None):
        """主菜单线条图标：用最少笔画表达入口含义。"""
        col = color or C_ACCENT
        w = 2
        s = self.screen
        if key == "single":
            # 一位棋手 + 一颗思考星芒
            pygame.draw.circle(s, col, (cx - 2, cy - 6), 4, w)
            pygame.draw.arc(s, col, pygame.Rect(cx - 11, cy + 1, 18, 16), math.pi, 2 * math.pi, w)
            pygame.draw.line(s, col, (cx + 7, cy - 4), (cx + 7, cy - 11), w)
            pygame.draw.line(s, col, (cx + 3, cy - 7), (cx + 11, cy - 7), w)
        elif key == "hotseat":
            # 两位棋手
            pygame.draw.circle(s, col, (cx - 6, cy - 5), 4, w)
            pygame.draw.circle(s, col, (cx + 6, cy - 5), 4, w)
            pygame.draw.arc(s, col, pygame.Rect(cx - 14, cy + 2, 15, 13), math.pi, 2 * math.pi, w)
            pygame.draw.arc(s, col, pygame.Rect(cx - 1, cy + 2, 15, 13), math.pi, 2 * math.pi, w)
        elif key == "host":
            # 信号塔：底座 + 向外扩散的无线电波
            pygame.draw.circle(s, col, (cx, cy - 7), 2)
            pygame.draw.line(s, col, (cx, cy - 4), (cx - 5, cy + 9), w)
            pygame.draw.line(s, col, (cx, cy - 4), (cx + 5, cy + 9), w)
            pygame.draw.arc(s, col, pygame.Rect(cx - 10, cy - 13, 20, 20), math.radians(205), math.radians(335), w)
            pygame.draw.arc(s, col, pygame.Rect(cx - 15, cy - 18, 30, 30), math.radians(215), math.radians(325), w)
        elif key == "join":
            # 门框 + 进入箭头
            pygame.draw.lines(s, col, False, [(cx - 8, cy - 4), (cx - 8, cy - 9), (cx + 2, cy - 9), (cx + 2, cy + 9), (cx - 8, cy + 9), (cx - 8, cy + 4)], w)
            pygame.draw.line(s, col, (cx - 3, cy), (cx + 11, cy), w)
            pygame.draw.lines(s, col, False, [(cx + 7, cy - 4), (cx + 11, cy), (cx + 7, cy + 4)], w)
        elif key == "tutorial":
            # 摊开的书
            pygame.draw.line(s, col, (cx, cy - 8), (cx, cy + 7), w)
            pygame.draw.lines(s, col, False, [(cx, cy - 8), (cx - 10, cy - 10), (cx - 10, cy + 5), (cx, cy + 7)], w)
            pygame.draw.lines(s, col, False, [(cx, cy - 8), (cx + 10, cy - 10), (cx + 10, cy + 5), (cx, cy + 7)], w)
            pygame.draw.line(s, col, (cx - 7, cy - 4), (cx - 3, cy - 4), 1)
            pygame.draw.line(s, col, (cx + 3, cy - 4), (cx + 7, cy - 4), 1)
        elif key == "records":
            # 棋谱纸页 + 回放三角，表示记录与复盘
            pygame.draw.lines(s, col, False, [(cx - 9, cy - 11), (cx + 3, cy - 11),
                                               (cx + 9, cy - 5), (cx + 9, cy + 11),
                                               (cx - 9, cy + 11), (cx - 9, cy - 11)], w)
            pygame.draw.line(s, col, (cx - 5, cy - 3), (cx + 3, cy - 3), 1)
            pygame.draw.line(s, col, (cx - 5, cy + 2), (cx + 1, cy + 2), 1)
            pygame.draw.polygon(s, col, [(cx - 4, cy + 6), (cx + 3, cy + 9), (cx - 4, cy + 12)])

    def draw_pill(self, rect, label, font=None, bg=None, fg=None, border=None):
        """通用小胶囊标签。"""
        rect = pygame.Rect(rect)
        font = font or self.f_tiny
        pygame.draw.rect(self.screen, bg or C_ACCENT_SOFT, rect, border_radius=rect.h // 2)
        if border is not None:
            pygame.draw.rect(self.screen, border, rect, width=1, border_radius=rect.h // 2)
        img = font.render(label, True, fg or C_ACCENT)
        self.screen.blit(img, img.get_rect(center=rect.center))

    def draw_eyebrow(self, text, y, x=None, center=True):
        """页眉小标题：一条短线 + 低对比大写字母，统一各页面节奏。"""
        f = self.f_tiny
        img = f.render(text, True, C_ACCENT)
        tw = img.get_width()
        total = tw + 28
        cx = SW // 2 if center else x
        start = (cx - total // 2) if center else cx
        self.screen.blit(img, (start + 28, y))
        line_y = y + img.get_height() // 2
        pygame.draw.line(self.screen, C_ACCENT_LINE, (start, line_y), (start + 18, line_y), 2)

    # ================= 主循环 =================
    def present(self):
        """把 1180x860 的逻辑画面等比缩放铺到可调整大小的窗口中"""
        cur = pygame.display.get_surface()
        if cur is not None:
            self.window = cur
        w, h = self.window.get_size()
        if (w, h) == (SW, SH):
            self.window.blit(self.screen, (0, 0))
            return
        scale = min(w / SW, h / SH)
        dw, dh = max(1, int(SW * scale)), max(1, int(SH * scale))
        offx, offy = (w - dw) // 2, (h - dh) // 2
        self.window.fill((18, 18, 20))
        scaled = pygame.transform.smoothscale(self.screen, (dw, dh))
        self.window.blit(scaled, (offx, offy))

    def to_logical(self, pos):
        """窗口像素坐标 → 1180x860 逻辑坐标"""
        try:
            w, h = pygame.display.get_surface().get_size()
        except Exception:
            return pos
        if w <= 0 or h <= 0:
            return pos
        scale = min(w / SW, h / SH)
        dw, dh = int(SW * scale), int(SH * scale)
        offx, offy = (w - dw) // 2, (h - dh) // 2
        return ((pos[0] - offx) / scale, (pos[1] - offy) / scale)

    def run(self):
        while self.running:
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    self.quit_all()
                    return
                if ev.type == pygame.VIDEORESIZE:
                    self.window = pygame.display.set_mode((max(360, ev.w), max(260, ev.h)), pygame.RESIZABLE)
                    continue
                self.on_event(ev)
            try:
                self.mouse_pos = self.to_logical(pygame.mouse.get_pos())
            except Exception:
                pass
            self.update()
            self.draw()
            self.present()
            pygame.display.flip()
            self.clock.tick(60)

    def quit_all(self):
        self.running = False
        if self.net:
            try:
                self.net.close()
            except Exception:
                pass

    # ================= 菜单 =================
    def menu_items(self):
        return [
            ("single", "单人模式（人机对战）", "执白先手，对战 1~8 级电脑；开局前可选难度"),
            ("hotseat", "双人模式（同一台电脑）", "白方先布阵，黑方后布阵，轮流落子"),
            ("host", "创建联机房间（主机 · 白方）", "同一 WiFi 可直接联机；不同 WiFi 请先安装免费组网工具"),
            ("join", "加入联机房间（客户端 · 黑方）", "输入主机 IP（可带 :50007）；不同 WiFi 请先用免费组网工具"),
            ("tutorial", "新手教学（交互式）", "三档教程：概括 / 中等 / 详细 + v1.2.0～v1.4.1 新变化"),
            ("records", "棋谱复盘（回放 / 导出）", "自动保存每一步走法；打开可逐步回放、自动播放并导出棋谱"),
        ]

    def draw_menu(self):
        """v1.4.1 主菜单：延续极简暖纸风格，加入棋谱复盘与快捷键指引入口。"""
        self.screen.fill(C_BG)
        # 背景只保留两道极淡的“河岸”弧线，柔和页面上缘
        arc_layer = pygame.Surface((SW, SH), pygame.SRCALPHA)
        pygame.draw.arc(arc_layer, (*C_ACCENT_LINE, 30), pygame.Rect(-160, -330, 780, 520), 0.24, math.pi - 0.24, 2)
        pygame.draw.arc(arc_layer, (*C_ACCENT_LINE, 24), pygame.Rect(560, -310, 760, 500), 0.18, math.pi - 0.18, 2)
        self.screen.blit(arc_layer, (0, 0))

        # 页眉：小标签 + 标题 + 一句定位
        self.text("RIVERBANK  ·  BOARD GAME", self.f_tiny, C_ACCENT, SW // 2, 30, center=True)
        self.text("河岸风云 · 军旗", self.f_title, C_TEXT, SW // 2, 56, center=True)
        self.text("10 × 11 交叉点棋盘   ·   界河两岸：黑方左岸 / 白方右岸   ·   白方先手", self.f_body, C_SUB, SW // 2, 122, center=True)

        items = self.menu_items()
        self.menu_buttons = []
        bw, bh, gap = 640, 58, 8
        x0 = (SW - bw) // 2
        y0 = 170
        for i, (key, title, sub) in enumerate(items):
            r = pygame.Rect(x0, y0 + i * (bh + gap), bw, bh)
            hover = r.collidepoint(self.mouse_pos)
            # 默认仅白底 + 发丝描边；悬停时出现浅投影和左侧墨绿标记
            self.card(r, fill=C_CARD, border=C_ACCENT_LINE if hover else C_LINE,
                      radius=14, shadow=hover, width=1)
            if hover:
                pygame.draw.rect(self.screen, C_ACCENT, (r.x, r.y + 13, 3, bh - 26), border_radius=2)
            # 线条图标（不使用 01~05 序号，画面更安静）
            badge = pygame.Rect(r.x + 18, r.centery - 18, 36, 36)
            pygame.draw.rect(self.screen, C_ACCENT_SOFT, badge, border_radius=10)
            self.draw_mode_icon(badge.centerx, badge.centery, key, C_ACCENT)
            self.text(title, self.f_h2, C_ACCENT if hover else C_TEXT, r.x + 72, r.y + 5)
            self.text(self.fit_text(sub, self.f_small, bw - 132), self.f_small, C_SUB, r.x + 73, r.y + 32)
            # 右侧箭头：默认淡色，悬停变为墨绿
            ax, ay = r.right - 25, r.centery
            pygame.draw.line(self.screen, C_ACCENT if hover else (198, 198, 190), (ax - 5, ay), (ax + 4, ay), 2)
            pygame.draw.lines(self.screen, C_ACCENT if hover else (198, 198, 190), False,
                              [(ax, ay - 5), (ax + 5, ay), (ax, ay + 5)], 2)
            self.menu_buttons.append((r, key))

        # 底部两个同风格小胶囊：快捷键指引 + 退出游戏
        btn_y = y0 + len(items) * (bh + gap) + 5
        guide_w, quit_w, btn_gap = 196, 148, 10
        gx = (SW - guide_w - btn_gap - quit_w) // 2
        gr = pygame.Rect(gx, btn_y, guide_w, 38)
        hover = gr.collidepoint(self.mouse_pos)
        pygame.draw.rect(self.screen, C_ACCENT_SOFT if hover else C_CARD, gr, border_radius=19)
        pygame.draw.rect(self.screen, C_ACCENT if hover else C_LINE, gr, width=1, border_radius=19)
        self.text("快捷键指引 · F1", self.f_small, C_ACCENT if hover else C_SUB,
                  gr.centerx, gr.y + 7, center=True)
        self.menu_buttons.append((gr, "shortcuts"))

        qr = pygame.Rect(gx + guide_w + btn_gap, btn_y, quit_w, 38)
        hover = qr.collidepoint(self.mouse_pos)
        pygame.draw.rect(self.screen, (250, 241, 238) if hover else C_CARD, qr, border_radius=19)
        pygame.draw.rect(self.screen, C_TERRA if hover else C_LINE, qr, width=1, border_radius=19)
        self.text("退出游戏", self.f_small, C_TERRA if hover else C_SUB, qr.centerx, qr.y + 7, center=True)
        self.menu_buttons.append((qr, "quit"))

        # 联机提示 + 免费组网工具入口：一条横向说明，不再套多层卡片
        notice = pygame.Rect(x0, 630, bw, 64)
        self.card(notice, fill=C_PANEL, border=C_LINE, radius=14, shadow=False)
        pygame.draw.rect(self.screen, C_ACCENT_LINE, (notice.x + 16, notice.y + 14, 3, 36), border_radius=2)
        self.text("只有同一 WiFi 下的两台电脑才能直接联机", self.f_small, C_TEXT, notice.x + 30, notice.y + 10)
        self.text("不同 WiFi 请先安装免费组网工具，再按软件内指引组网", self.f_tiny, C_SUB, notice.x + 30, notice.y + 36)
        guide_rect = pygame.Rect(notice.right - 184, notice.y + 13, 170, 38)
        self.draw_soft_button(guide_rect, "安装免费组网工具", font=self.f_small)
        self.menu_buttons.append((guide_rect, "net_guide"))

        # 规则速览：去掉底层色块，改用细分割线 + 两行居中速览
        tip_top = 716
        pygame.draw.line(self.screen, C_LINE, (x0, tip_top), (SW - x0, tip_top), 1)
        tip_line1 = "规则速览  ·  高铁可转弯不限格  ·  铁路直行不转弯  ·  高速 ≤5 格  ·  公路 1 格"
        tip_line2 = "兵可吃后和王  ·  拔旗 / 杀王获胜  ·  安全区每棋子终身最多停留 5 回合"
        self.text(tip_line1, self.f_tiny, C_SUB, SW // 2, tip_top + 15, center=True)
        self.text(tip_line2, self.f_tiny, C_SUB, SW // 2, tip_top + 39, center=True)
        self.text("全键盘快捷键：按 F1 查看快捷键指引，主菜单 1–6 直达各入口",
                  self.f_tiny, C_ACCENT, SW // 2, tip_top + 60, center=True)

        # 版本落款
        self.text("v1.4.1  ·  全键盘操作与快捷键指引", self.f_tiny, (152, 150, 143), SW // 2, 804, center=True)

    # ================= v1.4.1 快捷键指引 =================
    def shortcut_sections(self):
        """主菜单快捷键指引的内容：左侧通用 / 列表，右侧棋盘 / 教学与复盘。"""
        left = [
            ("通用与主菜单", [
                ("F1 / ?", "打开 / 关闭快捷键指引"),
                ("Esc", "取消选中 / 返回上一页"),
                ("1–6", "单人 / 双人 / 主机 / 加入 / 教学 / 棋谱"),
                ("G", "打开免费组网工具指引"),
                ("Q", "退出游戏（主菜单）"),
            ]),
            ("选择页与棋谱列表", [
                ("1–8", "选择人机难度"),
                ("1–4", "概括 / 中等 / 详细 / 新变化教程"),
                ("1–6", "打开对应保存的棋谱"),
                ("Esc / Backspace", "返回主菜单"),
            ]),
            ("组网指引与列表", [
                ("D / O / C", "下载页 / 官网说明 / 复制防火墙命令"),
                ("Esc / Backspace", "返回上一页"),
            ]),
        ]
        right = [
            ("棋盘操作（布阵 / 对弈 / 教学）", [
                ("方向键", "移动棋盘光标"),
                ("C", "对弈时轮流切换四座炮台"),
                ("Tab / Shift+Tab", "布阵切兵种；对弈切棋子 / 合法落点"),
                ("Enter / 空格", "放置、拿起、选中、落子"),
                ("1–9 / Del", "布阵直接选兵种 / 撤下棋子"),
                ("R / F", "布阵：随机布阵 / 完成布阵"),
                ("F / T / S", "对弈：开炮 / 起飞 / 待命"),
                ("R / D / U", "请求重开 / 求和 / 认输"),
                ("Y / N", "同意 / 拒绝对方请求"),
                ("E / V / B", "导出棋谱 / 复盘本局 / 返回菜单"),
            ]),
            ("交互式教学与棋谱复盘", [
                ("N / PageDown", "下一步"),
                ("P / PageUp", "上一步"),
                ("R", "重做本步 / 重新播放"),
                ("1–4 / A–D", "选择教学判断题选项"),
                ("M / Esc", "返回主菜单 / 返回教程选择页"),
                ("空格 / P", "复盘：播放 / 暂停"),
                ("← / →", "复盘：上一步 / 下一步"),
                ("Home / End", "复盘：回到开局 / 跳到终局"),
                ("E / Esc", "复盘：导出棋谱 / 返回"),
            ]),
        ]
        return left, right

    def draw_shortcut_card(self, rect, title, rows):
        self.card(rect, fill=C_PANEL, border=C_LINE, radius=14, shadow=False)
        pygame.draw.rect(self.screen, C_ACCENT, (rect.x + 16, rect.y + 12, 3, 18), border_radius=2)
        self.text(title, self.f_label, C_ACCENT, rect.x + 28, rect.y + 10)
        y = rect.y + 38
        for key_txt, desc in rows:
            key_w = min(166, max(72, self.f_tiny.size(key_txt)[0] + 20))
            kr = pygame.Rect(rect.x + 16, y, key_w, 22)
            pygame.draw.rect(self.screen, C_ACCENT_SOFT, kr, border_radius=6)
            self.text(self.fit_text(key_txt, self.f_tiny, key_w - 12), self.f_tiny, C_ACCENT,
                      kr.centerx, kr.y + 4, center=True)
            self.text(self.fit_text(desc, self.f_small, rect.w - key_w - 48), self.f_small, C_TEXT,
                      rect.x + 16 + key_w + 10, y + 1)
            y += 29

    def shortcut_rects(self, left, right):
        """计算指引卡片位置，返回 (panel_rect, close_rect, list[(rect,title,rows)])。"""
        panel = pygame.Rect(64, 32, 1052, 796)
        close_r = pygame.Rect(panel.right - 170, panel.y + 22, 130, 36)
        cards = []
        lx, lw = panel.x + 28, 486
        rx, rw = panel.x + 540, panel.w - 568
        ly = panel.y + 104
        for title, rows in left:
            h = 44 + len(rows) * 29
            cards.append((pygame.Rect(lx, ly, lw, h), title, rows))
            ly += h + 12
        ry = panel.y + 104
        for title, rows in right:
            h = 44 + len(rows) * 29
            cards.append((pygame.Rect(rx, ry, rw, h), title, rows))
            ry += h + 12
        return panel, close_r, cards

    def draw_shortcuts(self):
        """快捷键指引浮层：半透明遮罩 + 与主界面一致的暖纸卡片。"""
        left, right = self.shortcut_sections()
        panel, close_r, cards = self.shortcut_rects(left, right)
        self.shortcut_panel_rect = panel
        self.shortcut_close_rect = close_r
        overlay = pygame.Surface((SW, SH), pygame.SRCALPHA)
        overlay.fill((24, 34, 33, 152))
        self.screen.blit(overlay, (0, 0))
        self.card(panel, fill=C_CARD, border=C_ACCENT_LINE, radius=22, shadow=True, width=1)
        self.draw_eyebrow("KEYBOARD SHORTCUTS  ·  FULL CONTROL", panel.y + 18)
        self.text("快捷键指引", self.f_h1, C_TEXT, panel.x + 30, panel.y + 36)
        self.text("所有页面与棋盘操作都能用键盘完成  ·  按 F1 / ? 或 Esc 关闭",
                  self.f_small, C_SUB, panel.x + 30, panel.y + 76)
        hover = close_r.collidepoint(self.mouse_pos)
        self.draw_soft_button(close_r, "关闭 · Esc", font=self.f_small,
                              tone="accent" if hover else "neutral")
        for rect, title, rows in cards:
            self.draw_shortcut_card(rect, title, rows)
        self.text("提示：鼠标右键可取消选中；棋盘上的墨绿双环是键盘光标。",
                  self.f_tiny, C_SUB, SW // 2, panel.bottom - 28, center=True)

    # ================= 免费组网工具指引 =================
    def open_url(self, url):
        try:
            webbrowser.open(url)
            return True
        except Exception:
            return False

    def open_net_guide(self, auto_open=True):
        """进入软件内组网指引；同时由用户本机浏览器打开官方下载页（不内置第三方安装包）。"""
        if self.scene != "netguide":
            self.guide_return = self.scene if self.scene in ("menu", "game") else "menu"
        self.scene = "netguide"
        self.guide_note = ""
        if auto_open:
            self.open_url(NET_DOWNLOAD_URL)

    def leave_net_guide(self):
        self.scene = self.guide_return if self.guide_return in ("menu", "game") else "menu"
        if self.scene == "game" and self.state is None:
            self.scene = "menu"

    def copy_fw_command(self):
        try:
            import tkinter as tk
            r = tk.Tk()
            r.withdraw()
            r.clipboard_clear()
            r.clipboard_append(NET_FW_COMMAND)
            r.update()
            r.destroy()
            self.guide_note = "已复制！请到主机电脑，以管理员身份打开 PowerShell，右键粘贴后回车运行。"
        except Exception:
            self.guide_note = "复制失败，请手动选中上方命令复制。"

    def draw_net_guide(self):
        """免费组网指引页：软件内一步一步说明 + 官方入口按钮。"""
        s = self.screen
        s.fill(C_BG)
        self.menu_buttons = []
        self.draw_eyebrow("ONLINE PLAY  ·  FREE LAN GUIDE", 24)
        self.text("不同 WiFi 联机 · 免费组网指引", self.f_h1, C_TEXT, SW // 2, 52, center=True)
        self.text("同一 WiFi 可直接联机；不同 WiFi 请按下面四步安装免费组网工具",
                  self.f_small, C_SUB, SW // 2, 94, center=True)
        pygame.draw.line(s, C_LINE, (68, 128), (SW - 68, 128), 1)

        # 左侧：四步说明
        lx, lw, top = 68, 632, 144
        for i, (num, title, body) in enumerate(NET_GUIDE_STEPS):
            y = top + i * 102
            r = pygame.Rect(lx, y, lw, 92)
            self.card(r, fill=C_CARD, border=C_LINE, radius=14, shadow=False)
            cx, cy = lx + 36, y + 46
            pygame.draw.rect(s, C_ACCENT_SOFT, (cx - 17, cy - 17, 34, 34), border_radius=10)
            nimg = self.f_body.render(num, True, C_ACCENT)
            s.blit(nimg, nimg.get_rect(center=(cx, cy)))
            self.text(title, self.f_h2, C_TEXT, lx + 68, y + 9)
            self.draw_wrapped(body, self.f_small, C_SUB, lx + 70, y + 42, lw - 94, 21)

        # 左下：防火墙放行命令
        fy = top + 4 * 102
        fw = pygame.Rect(lx, fy, lw, 158)
        self.card(fw, fill=C_PANEL, border=C_LINE, radius=14, shadow=False)
        self.text("连不上？在主机放行防火墙端口 50007", self.f_label, C_TEXT, lx + 20, fy + 12)
        cp = pygame.Rect(lx + lw - 20 - 112, fy + 8, 112, 30)
        self.draw_soft_button(cp, "复制放行命令", font=self.f_tiny)
        self.menu_buttons.append((cp, "netguide_copy_fw"))
        self.text("以管理员身份打开 PowerShell，粘贴并回车运行一次：",
                  self.f_tiny, C_SUB, lx + 20, fy + 38)
        cmd_box = pygame.Rect(lx + 20, fy + 58, lw - 40, 46)
        pygame.draw.rect(s, C_CARD, cmd_box, border_radius=10)
        pygame.draw.rect(s, C_LINE, cmd_box, width=1, border_radius=10)
        self.text('New-NetFirewallRule -DisplayName "RiverChess 50007"', self.f_tiny, C_TEXT, cmd_box.x + 14, cmd_box.y + 5)
        self.text("-Direction Inbound -Protocol TCP -LocalPort 50007 -Action Allow", self.f_tiny,
                  C_TEXT, cmd_box.x + 14, cmd_box.y + 23)
        note = self.guide_note or "运行后重新创建联机房间，再让客户端输入主机的虚拟 IP。"
        self.text(self.fit_text(note, self.f_tiny, lw - 40), self.f_tiny,
                  C_ACCENT if self.guide_note else C_SUB, lx + 20, fy + 118)

        # 右侧：官方入口与检查清单
        rx, rw, ry, rh = 722, 390, 144, 578
        rc = pygame.Rect(rx, ry, rw, rh)
        self.card(rc, fill=C_CARD, border=C_LINE, radius=18, shadow=True)
        bx, bwid = rx + 28, rw - 56
        self.text("官方入口", self.f_h2, C_TEXT, bx, ry + 18)
        self.draw_wrapped("第三方软件由官方提供，本游戏不捆绑、不代装。请自行下载、同意协议并登录。",
                          self.f_small, C_SUB, bx, ry + 52, bwid, 21)

        pr = pygame.Rect(bx, ry + 112, bwid, 46)
        self.add_button("netguide_download", pr, "打开官方下载页", enabled=True,
                        color=C_ACCENT, font=self.f_body)
        self.buttons.pop()
        self.menu_buttons.append((pr, "netguide_download"))

        sr = pygame.Rect(bx, ry + 170, bwid, 44)
        self.draw_soft_button(sr, "打开官网说明", font=self.f_body)
        self.menu_buttons.append((sr, "netguide_tutorial"))

        chk = pygame.Rect(bx, ry + 232, bwid, 166)
        self.card(chk, fill=C_PANEL, border=C_LINE, radius=12, shadow=False)
        self.text("小白检查清单", self.f_label, C_ACCENT, chk.x + 16, chk.y + 12)
        checks = [
            "· 两台电脑都安装并登录同一个贝锐账号",
            "· 两台电脑都加入了同一网络，各有虚拟 IP",
            "· 客户端填主机虚拟 IP，不是 192.168.x.x",
            "· 主机先创建房间，客户端再加入",
        ]
        cy2 = chk.y + 42
        for line in checks:
            self.text(self.fit_text(line, self.f_tiny, bwid - 36), self.f_tiny, C_TEXT, chk.x + 16, cy2)
            cy2 += 28

        self.draw_wrapped("浏览器会自动打开下载页；若未弹出，请点击上方按钮。",
                          self.f_tiny, C_SUB, bx, ry + 412, bwid, 20)

        br = pygame.Rect(bx, ry + rh - 58, bwid, 42)
        self.draw_soft_button(br, "返回联机房间" if self.guide_return == "game" else "返回主菜单",
                              font=self.f_body, tone="neutral")
        self.menu_buttons.append((br, "netguide_back"))

        self.text("本游戏不内置任何第三方安装包；组网软件由其官方提供，相关协议与费用以官方说明为准。",
                  self.f_tiny, C_SUB, SW // 2, 754, center=True)

    def draw_difficulty(self):
        """人机对战难度选择界面（1~8 级），延续主菜单的线条与留白。"""
        self.screen.fill(C_BG)
        self.draw_eyebrow("AI OPPONENT  ·  LEVEL 1–8", 18)
        self.text("选择人机难度", self.f_title, C_TEXT, SW // 2, 34, center=True)
        self.text("您执白方先手，电脑执黑方  ·  难度越高，算得越深、失误越少",
                  self.f_body, C_SUB, SW // 2, 96, center=True)
        self.menu_buttons = []
        bw, bh, gap = 740, 68, 8
        x0 = (SW - bw) // 2
        y0 = 134
        tier_colors = {
            1: (104, 142, 116), 2: (82, 132, 140), 3: (35, 84, 78),
            4: (166, 124, 74), 5: (172, 82, 66),
            6: (122, 88, 132), 7: (156, 116, 48), 8: (78, 92, 112),
        }
        for lv in range(1, 9):
            r = pygame.Rect(x0, y0 + (lv - 1) * (bh + gap), bw, bh)
            hover = r.collidepoint(self.mouse_pos)
            edge = tier_colors[lv]
            self.card(r, fill=C_CARD, border=edge if hover else C_LINE,
                      radius=14, shadow=hover, width=1)
            if hover:
                pygame.draw.rect(self.screen, edge, (r.x, r.y + 16, 3, bh - 32), border_radius=2)
            # 左侧等级：柔和色块 + 数字，不再使用高饱和大圆
            badge = pygame.Rect(r.x + 20, r.centery - 16, 32, 32)
            tint = tuple(int(255 * 0.84 + c * 0.16) for c in edge)
            pygame.draw.rect(self.screen, tint, badge, border_radius=9)
            num = self.f_h2.render(str(lv), True, edge)
            self.screen.blit(num, num.get_rect(center=badge.center))
            self.text(ai_mod.LEVEL_NAMES[lv], self.f_h2, edge if hover else C_TEXT, r.x + 68, r.y + 7)
            self.text(ai_mod.LEVEL_DESC[lv], self.f_small, C_SUB, r.x + 69, r.y + 37)
            if lv == self.ai_level:
                pill = pygame.Rect(r.right - 106, r.centery - 13, 82, 26)
                self.draw_pill(pill, "上次选择", self.f_tiny, C_ACCENT_SOFT, C_ACCENT)
            else:
                ax, ay = r.right - 24, r.centery
                col = edge if hover else (198, 198, 190)
                pygame.draw.line(self.screen, col, (ax - 4, ay), (ax + 4, ay), 2)
                pygame.draw.lines(self.screen, col, False, [(ax, ay - 4), (ax + 4, ay), (ax, ay + 4)], 2)
            self.menu_buttons.append((r, f"level_{lv}"))
        br = pygame.Rect((SW - 168) // 2, y0 + 8 * (bh + gap) + 10, 168, 42)
        self.draw_soft_button(br, "返回主菜单", font=self.f_small, tone="neutral")
        self.menu_buttons.append((br, "back_menu"))

    # ================= 新手交互教学 =================
    def open_tutorial_select(self):
        """进入教学档位选择页（概括性 / 中等 / 详细）。"""
        if self.net:
            try:
                self.net.close()
            except Exception:
                pass
        self.net = None
        self.mode = None
        self.state = None
        self.selected = None
        self.dests = {}
        self.effects = []
        self.ai_thinking = False
        self.awaiting = False
        self.pending_request = None
        self.kb_cursor = None
        self.tut_finished = False
        self.scene = "tutorial_select"
        self.message = ""

    def start_tutorial(self, level=None):
        """从选择页进入指定档位的交互式新手教学。"""
        if self.net:
            try:
                self.net.close()
            except Exception:
                pass
        self.net = None
        self.mode = "tutorial"
        self.ai_thinking = False
        self.awaiting = False
        self.tut_level = level if level in tutorial_mod.LEVELS else tutorial_mod.DEFAULT_LEVEL
        self.tut_steps = tutorial_mod.get_steps(self.tut_level)
        self.tut_index = 0
        self.tut_stage = 0
        self.tut_done = False
        self.tut_finished = False
        self.load_tutorial_step()

    def tutorial_total(self):
        return len(self.tut_steps)

    def tutorial_step(self):
        return self.tut_steps[min(self.tut_index, len(self.tut_steps) - 1)]

    def load_tutorial_step(self):
        self.tut_stage = 0
        self.tut_done = False
        self.tut_finished = False
        step = self.tutorial_step()
        self.state = tutorial_mod.build_step_state(step)
        self.selected = None
        self.dests = {}
        self.setup_kind = "QUEEN"
        self.message = ""
        self.effects = []
        self.last_seen_seq = 0
        self.ai_next_time = 0.0
        self.tut_feedback = "先读懂「规则精讲」，再在棋盘上亲手验证或在右侧做出判断。"
        self.tut_feedback_kind = "idle"
        self.kb_cursor = None
        self.scene = "tutorial"

    def tutorial_back_to_menu(self):
        self.state = None
        self.selected = None
        self.dests = {}
        self.effects = []
        self.mode = None
        self.tut_finished = False
        self.scene = "menu"

    def tutorial_restart_step(self):
        if self.tut_finished:
            self.start_tutorial(self.tut_level)
        else:
            self.load_tutorial_step()

    def tutorial_prev(self):
        """上一步：从完成页可回到最后一页；第一页时按钮禁用。"""
        if self.tut_finished:
            self.tut_finished = False
            self.load_tutorial_step()
            return
        if self.tut_index > 0:
            self.tut_index -= 1
            self.load_tutorial_step()

    def tutorial_next(self):
        """下一步始终可用：允许按自己的节奏跳过尚未操作/判断的页面。"""
        if self.tut_finished:
            return
        if self.tut_index + 1 >= self.tutorial_total():
            self.tut_finished = True
            self.selected = None
            self.dests = {}
            self.kb_cursor = None
            self.tut_feedback = ""
            return
        self.tut_index += 1
        self.load_tutorial_step()

    def tutorial_set_feedback(self, kind, text):
        self.tut_feedback_kind = kind
        self.tut_feedback = text

    def tutorial_stage_complete(self, step):
        """当前阶段完成：还有下一阶段就推进，否则整步完成。"""
        stages = tutorial_mod.stages_of(step)
        if self.tut_stage + 1 < len(stages):
            done_msg = tutorial_mod.progress_text(step, self.tut_stage)
            self.tut_stage += 1
            self.tutorial_set_feedback("ok", done_msg or "这一步完成了，继续按规则进行下一回合。")
            return
        self.tut_done = True
        self.tutorial_set_feedback("ok", step["success"])

    def tutorial_answer(self, option_index):
        """规则判断题：选对才完成本步，选错给出原因并可重选。"""
        if self.tut_finished or self.tut_done or self.state is None:
            return
        step = self.tutorial_step()
        if step.get("kind") != "quiz":
            return
        options = step.get("options", [])
        if not (0 <= option_index < len(options)):
            return
        _label, correct, why = options[option_index]
        if correct:
            self.tut_done = True
            self.tutorial_set_feedback("ok", why)
        else:
            self.tutorial_set_feedback("warn", why + " 再想一想，重新选择。")

    def tutorial_after_click(self, clicked_node=None):
        """棋盘点击后更新教学提示（坐标点击、动作阶段纠错）。"""
        if self.tut_finished or self.tut_done or self.state is None:
            return
        step = self.tutorial_step()
        if step.get("kind") != "action":
            return
        stage = tutorial_mod.stage_at(step, self.tut_stage)
        expected = stage.get("expect")
        if expected and expected[0] == "find":
            want = expected[1]
            if clicked_node == want:
                self.tutorial_stage_complete(step)
            elif clicked_node is None:
                self.tutorial_set_feedback("warn", "没有点到交叉点：请点击横线与纵线的交点，而不是方格中间。")
            else:
                self.tutorial_set_feedback("warn", f"你点的是 {clicked_node}，不是 {want}。{tutorial_mod.hint_text(step, self.tut_stage)}")
            return
        # 普通走棋/选炮台阶段：如果选了无关棋子，及时提醒
        if expected and expected[0] in ("move", "fire", "takeoff"):
            src = stage.get("focus_src") or expected[1]
            if src and src != "*" and self.selected is not None and self.selected != src:
                self.tutorial_set_feedback("warn", tutorial_mod.hint_text(step, self.tut_stage))

    def tutorial_validate_action(self, action):
        """教学里只允许执行当前阶段要求的动作，避免新手误走导致局面跑偏。"""
        if self.tut_finished:
            return False
        if self.tut_done:
            self.tutorial_set_feedback("idle", "本步已经完成啦，点「下一步」继续，或点「上一步」回顾。")
            return False
        step = self.tutorial_step()
        if tutorial_mod.matches_action(step, self.tut_stage, action, self.state):
            return True
        self.tutorial_set_feedback("warn", tutorial_mod.hint_text(step, self.tut_stage))
        return False

    def tutorial_after_action(self, action):
        step = self.tutorial_step()
        self.tutorial_stage_complete(step)

    def tutorial_focus_nodes(self):
        """当前阶段在棋盘上应点的节点（金色脉冲光圈）。"""
        if self.tut_finished or self.tut_done or self.state is None or not self.tut_steps:
            return []
        step = self.tutorial_step()
        if step.get("kind") != "action":
            return []
        stage = tutorial_mod.stage_at(step, self.tut_stage)
        expected = stage.get("expect") or (None, None, None)
        if expected[0] in ("find", "stay"):
            return []
        if expected[0] == "land":
            return []       # 空中阶段：所有可降落机场已有天蓝色“降”高亮
        src = stage.get("focus_src") or expected[1]
        if not src or src == "*":
            return []
        if self.selected == src:
            dst = stage.get("focus_dst") or expected[2]
            if dst and dst != "*":
                return [(dst, stage.get("focus_label") or "走这里")]
            return []
        return [(src, "选它")]

    def _paint_tutorial_focus(self, layer):
        focus = self.tutorial_focus_nodes()
        if not focus:
            return False
        pulse = (math.sin(time.time() * 4.2) + 1.0) / 2.0
        for node, label in focus:
            cx, cy = node_xy(node)
            radius = int(30 + 4 * pulse)
            pygame.draw.circle(layer, (*C_GOLD, 58), (cx, cy), radius, 5)
            pygame.draw.circle(layer, (*C_GOLD, 230), (cx, cy), radius, 2)
            self._paint_fx_text(layer, label, cx, cy - 47, (162, 118, 38), 248, self.f_tiny)
        return True

    def draw_tutorial_select(self):
        """新手教学选择：概括性 / 中等 / 详细 + v1.2.0～v1.4.1 新变化专栏。"""
        self.screen.fill(C_BG)
        self.menu_buttons = []
        self.draw_eyebrow("INTERACTIVE TUTORIAL  ·  LEARN BY DOING", 26)
        self.text("新手教学 · 选择教程", self.f_title, C_TEXT, SW // 2, 48, center=True)
        self.text("三档从零讲起：概括 / 中等 / 详细  ·  另设「v1.2.0～v1.4.1 的新变化」专栏",
                  self.f_body, C_SUB, SW // 2, 104, center=True)
        bw, bh, gap = 780, 114, 10
        x0 = (SW - bw) // 2
        y0 = 142
        edge_colors = {
            "summary": (106, 144, 118),
            "medium": (66, 118, 124),
            "detail": (166, 124, 74),
            "whatsnew": (174, 90, 68),
        }
        for i, key in enumerate(tutorial_mod.LEVEL_ORDER):
            info = tutorial_mod.LEVELS[key]
            r = pygame.Rect(x0, y0 + i * (bh + gap), bw, bh)
            hover = r.collidepoint(self.mouse_pos)
            edge = edge_colors.get(key, C_ACCENT)
            self.card(r, fill=C_CARD, border=edge if hover else C_LINE,
                      radius=15, shadow=hover, width=1)
            if hover:
                pygame.draw.rect(self.screen, edge, (r.x, r.y + 26, 3, bh - 52), border_radius=2)
            # 左侧小徽章：柔色圆角方块 + 档位编号 / “新”
            bcx, bcy = r.x + 46, r.centery
            tint = tuple(int(255 * 0.84 + c * 0.16) for c in edge)
            badge = pygame.Rect(bcx - 19, bcy - 19, 38, 38)
            pygame.draw.rect(self.screen, tint, badge, border_radius=10)
            label = "新" if key == "whatsnew" else str(i + 1)
            num = self.f_h2.render(label, True, edge)
            self.screen.blit(num, num.get_rect(center=(bcx, bcy)))
            self.text(info["name"], self.f_h2, C_TEXT, r.x + 88, r.y + 11)
            # 页数胶囊
            pill = pygame.Rect(r.right - 140, r.y + 14, 92, 25)
            self.draw_pill(pill, f"共 {info['pages']} 页", self.f_tiny, C_ACCENT_SOFT, C_ACCENT)
            self.draw_wrapped(info["desc"], self.f_small, C_SUB,
                              r.x + 90, r.y + 50, bw - 150, 23)
            ax, ay = r.right - 24, r.centery + 2
            col = edge if hover else (198, 198, 190)
            pygame.draw.line(self.screen, col, (ax - 4, ay), (ax + 4, ay), 2)
            pygame.draw.lines(self.screen, col, False, [(ax, ay - 4), (ax + 4, ay), (ax, ay + 4)], 2)
            self.menu_buttons.append((r, f"tut_level_{key}"))
        bottom = y0 + len(tutorial_mod.LEVEL_ORDER) * (bh + gap)
        br = pygame.Rect((SW - 168) // 2, bottom + 14, 168, 42)
        self.draw_soft_button(br, "返回主菜单", font=self.f_small, tone="neutral")
        self.menu_buttons.append((br, "back_menu"))

    def draw_tutorial(self):
        self.screen.fill(C_BG)
        self.buttons = []
        self.tray_rects = []
        if self.state is None:
            return
        self.draw_board()
        self.draw_tutorial_sidebar()

    def _draw_tutorial_nav(self, x, w, nav_y=798):
        """每一页（含完成页）都固定显示：重做 / 上一步 / 下一步 / 主菜单。"""
        restart_label = "再学一遍" if self.tut_finished else "重做本步"
        prev_enabled = self.tut_finished or self.tut_index > 0
        next_enabled = not self.tut_finished
        self.add_soft_button("tut_restart", (x, nav_y, 84, 40), restart_label,
                             enabled=True, font=self.f_small, tone="neutral")
        self.add_soft_button("tut_prev", (x + 90, nav_y, 104, 40), "上一步",
                             enabled=prev_enabled, font=self.f_small, tone="neutral")
        self.add_button("tut_next", (x + 200, nav_y, 140, 40), "下一步",
                        enabled=next_enabled, color=C_ACCENT, font=self.f_small)
        self.add_soft_button("tut_back", (x + 346, nav_y, 90, 40), "主菜单",
                             enabled=True, font=self.f_small, tone="neutral")
        self._tut_layout_bottom = nav_y + 40

    def draw_tutorial_sidebar(self):
        st = self.state
        s = self.screen
        panel = pygame.Rect(SX - 14, 8, SW - SX + 6, SH - 16)
        self.card(panel, fill=C_CARD, border=C_LINE, radius=22, shadow=True)
        x, w = SX, 436
        y = 22
        pygame.draw.rect(s, C_ACCENT, (x, y + 5, 3, 18), border_radius=2)
        self.text("新手教学 · 交互式", self.f_h2, C_TEXT, x + 12, y)
        info = tutorial_mod.LEVELS.get(self.tut_level, tutorial_mod.LEVELS[tutorial_mod.DEFAULT_LEVEL])
        total = max(1, self.tutorial_total())
        if self.tut_finished:
            status_text = "已完成"
            status_w = 68
        else:
            status_text = f"{info['short']} · {self.tut_index + 1}/{total} 步"
            status_w = max(92, self.f_tiny.size(status_text)[0] + 26)
        self.draw_pill(pygame.Rect(x + w - status_w, y + 1, status_w, 26), status_text,
                       self.f_tiny, C_ACCENT_SOFT if self.tut_finished else C_PANEL,
                       C_ACCENT if self.tut_finished else C_SUB, C_LINE)
        # 进度条
        py = y + 42
        pygame.draw.rect(s, C_DISABLED, (x, py, w, 5), border_radius=3)
        if self.tut_finished:
            frac = 1.0
        else:
            frac = (self.tut_index + (1.0 if self.tut_done else 0.35)) / total
        if frac > 0:
            pygame.draw.rect(s, C_ACCENT, (x, py, max(5, int(w * frac)), 5), border_radius=3)
        y = 78
        pygame.draw.line(s, C_LINE, (x, y), (x + w, y), 1)
        y = 90
        if self.tut_finished:
            self.draw_tutorial_finished(x, y, w)
            return
        step = self.tutorial_step()
        kind = step.get("kind", "action")
        self.text(self.fit_text(step["title"], self.f_h2, w - 10), self.f_h2, C_TEXT, x, y)
        y += 38

        # ---------- 规则精讲（本步重点，放在最前面） ----------
        rules = step.get("rules", [])
        bullet_w = w - 46
        line_h = 23
        total_rule_h = 0
        blocks = []
        for item in rules:
            lines = self.wrapped_line_count(item, self.f_small, bullet_w)
            blocks.append((item, lines))
            total_rule_h += lines * line_h + 4
        if blocks:
            total_rule_h -= 4
        rule_h = 34 + total_rule_h + 9
        rr = pygame.Rect(x, y, w, rule_h)
        self.card(rr, fill=C_PANEL, border=C_ACCENT_LINE, radius=14, shadow=False)
        pygame.draw.rect(s, C_ACCENT, (rr.x, rr.y + 10, 4, 20), border_radius=2)
        self.text("规则精讲", self.f_label, C_ACCENT, rr.x + 16, rr.y + 8)
        pill = pygame.Rect(rr.right - 94, rr.y + 7, 80, 22)
        pygame.draw.rect(s, C_ACCENT_SOFT, pill, border_radius=11)
        self.text("本步重点", self.f_tiny, C_ACCENT, pill.centerx, pill.y + 3, center=True)
        ry = rr.y + 34
        for item, lines in blocks:
            pygame.draw.circle(s, C_ACCENT_LINE, (rr.x + 18, ry + 10), 3)
            self.draw_wrapped(item, self.f_small, C_TEXT, rr.x + 30, ry, bullet_w, line_h)
            ry += lines * line_h + 4
        y = rr.bottom + 8

        # ---------- 亲手验证 / 你来判断 ----------
        is_quiz = kind == "quiz"
        if is_quiz:
            task_label = "你来判断"
            task_text = step.get("question", "")
            task_edge = (230, 208, 186)
            task_bar = C_TERRA
        else:
            task_label = "亲手验证"
            task_text = tutorial_mod.goal_text(step, self.tut_stage)
            task_edge = (232, 222, 202)
            task_bar = C_GOLD
        task_lines = self.wrapped_line_count(task_text, self.f_body, w - 46)
        task_h = 38 + task_lines * 26
        tr = pygame.Rect(x, y, w, task_h)
        self.card(tr, fill=(255, 253, 247), border=task_edge, radius=14, shadow=False)
        pygame.draw.rect(s, task_bar, (tr.x + 12, tr.y + 10, 3, task_h - 20), border_radius=2)
        self.text(task_label, self.f_label, task_bar if not is_quiz else C_TERRA, tr.x + 24, tr.y + 8)
        self.draw_wrapped(task_text, self.f_body, C_TEXT, tr.x + 24, tr.y + 29, w - 46, 26)
        y = tr.bottom + 8

        # ---------- 反馈 / 提示卡片 ----------
        fb = self.tut_feedback or ""
        fb_lines = self.wrapped_line_count(fb, self.f_small, w - 42) if fb else 1
        fb_h = max(58, 35 + fb_lines * 22)
        if self.tut_feedback_kind == "ok":
            fill, edge, label, lc, tc = C_ACCENT_SOFT, C_ACCENT_LINE, "完成 / 进展", C_ACCENT, C_ACCENT
        elif self.tut_feedback_kind == "warn":
            fill, edge, label, lc, tc = (253, 240, 236), (220, 160, 144), "再试一次", C_TERRA, (156, 88, 68)
        else:
            fill, edge, label, lc, tc = C_PANEL, C_LINE, "操作提示", C_SUB, C_SUB
        fbrect = pygame.Rect(x, y, w, fb_h)
        self.card(fbrect, fill=fill, border=edge, radius=14, shadow=False)
        pygame.draw.rect(s, edge, (fbrect.x + 12, fbrect.y + 10, 3, fb_h - 20), border_radius=2)
        self.text(label, self.f_label, lc, fbrect.x + 24, fbrect.y + 8)
        if fb:
            self.draw_wrapped(fb, self.f_small, tc, fbrect.x + 24, fbrect.y + 27, w - 42, 22)

        # ---------- 判断选项 / 上下文动作按钮（位于固定导航栏上方） ----------
        nav_y = 798
        pre_bottom = fbrect.bottom
        self._tut_overlap = False
        if is_quiz and not self.tut_done:
            options = step.get("options", [])
            opt_gap = 5
            opt_items = []
            for i, item in enumerate(options):
                label = f"{'ABC'[i]}. {item[0]}"
                lines = self.wrapped_line_count(label, self.f_small, w - 28)
                opt_items.append((label, max(34, 12 + lines * 22)))
            total_h = sum(h for _l, h in opt_items) + opt_gap * (len(opt_items) - 1)
            oy = max(fbrect.bottom + 10, 592)
            oy = min(oy, nav_y - 8 - total_h)
            if oy < fbrect.bottom + 6:
                self._tut_overlap = True
            yy = oy
            for i, (label, oh) in enumerate(opt_items):
                self.add_soft_option(f"quiz_{i}", (x, yy, w, oh), label, font=self.f_small)
                yy += oh + opt_gap
            pre_bottom = yy - opt_gap
        else:
            stage = tutorial_mod.stage_at(step, self.tut_stage)
            expected = stage.get("expect") or (None, None, None)
            by = max(fbrect.bottom + 10, nav_y - 8 - 46)
            if by + 46 > nav_y - 6:
                by = nav_y - 6 - 46
            if by < fbrect.bottom + 6:
                self._tut_overlap = True
            has_ctx = False
            if not self.tut_done:
                if self.selected in CANNON_BY_ID and st.can_fire(self.selected):
                    self.add_button("fire", (x, by, w, 46), "开炮（占一回合）",
                                    enabled=True, color=C_TERRA)
                    has_ctx = True
                elif self.selected and st.can_takeoff(self.selected):
                    self.add_button("takeoff", (x, by, w, 46), "在此机场起飞（占一回合）",
                                    enabled=True, color=C_ACCENT, font=self.f_small)
                    has_ctx = True
                elif expected[0] == "stay":
                    self.add_soft_button("stay", (x, by, w, 46), "待命（跳过回合）",
                                         enabled=True, font=self.f_body)
                    has_ctx = True
            if has_ctx:
                pre_bottom = by + 46
        self._tut_pre_nav_bottom = pre_bottom
        self._draw_tutorial_nav(x, w, nav_y)

    def draw_tutorial_finished(self, x, y, w):
        info = tutorial_mod.LEVELS.get(self.tut_level, tutorial_mod.LEVELS[tutorial_mod.DEFAULT_LEVEL])
        self.text(self.fit_text(f"恭喜完成「{info['name']}」！", self.f_h2, w - 10),
                  self.f_h2, C_ACCENT, x, y)
        y += 42
        y = self.draw_wrapped(f"你已完成 {self.tutorial_total()} 步规则学习与亲手验证，规则都读懂了，再去实战中巩固吧！",
                              self.f_body, C_TEXT, x, y, w, 28)
        y += 8
        learned = [
            "棋盘坐标、界河、阵营与白方先手",
            "棋子配置与明牌布阵限制",
            "公路 / 高速 / 铁路 / 高铁走法",
            "阻挡、不能吃的敌子与吃子等级",
            "兵吃后 / 王无战力 / 杀王获胜",
            "地雷同归于尽；炸弹撞子才炸",
            "安全区：空时可进、有子闭锁，终身最多 5 回合",
            "炮台：登/开/下各一回合，敌我不分",
            "机场：任意空机场起降，王不能乘机",
            "回合待命；重开 / 求和 / 认输均需对方同意",
            "拔旗或杀王获胜；联机：同 WiFi 直连或组网",
            "v1.4.0 新增棋谱记录、复盘与导出",
            "v1.4.1 全键盘操作，按 F1 打开快捷键指引",
        ]
        box_h = 16 + len(learned) * 28 + 8
        box = pygame.Rect(x, y, w, box_h)
        self.card(box, fill=C_PANEL, border=C_LINE, radius=14, shadow=False)
        ly = box.y + 12
        for item in learned:
            pygame.draw.circle(self.screen, C_ACCENT_LINE, (box.x + 20, ly + 10), 3)
            self.text(self.fit_text(item, self.f_small, w - 52), self.f_small, C_TEXT,
                      box.x + 34, ly)
            ly += 28
        self._tut_pre_nav_bottom = box.bottom
        self._tut_overlap = False
        self._draw_tutorial_nav(x, w, 798)

    # ================= v1.4.0 棋谱记录 / 复盘 =================
    def open_records(self):
        self.scene = "records"
        self.buttons = []
        self.record_rows = record_mod.list_saved_records(8)
        self.replay_notice = ""

    def maybe_autosave_record(self):
        st = self.state
        if st is None or st.phase != "over" or self.record_saved:
            return
        if self.mode not in ("single", "hotseat", "host", "client"):
            return
        if not st.initial_state:
            return
        rec = record_mod.build_record(st, self.mode, self.ai_level)
        try:
            self.record_save_path = record_mod.autosave_record(rec)
            self.record_saved = True
        except Exception:
            pass

    def open_replay(self, record, return_to="records"):
        """载入棋谱并重建每一步局面，进入逐步复盘界面。"""
        states = record_mod.rebuild_states(record)
        if not states:
            self.replay_notice = "这份棋谱缺少初始布阵，无法回放。"
            self.scene = "records"
            return False
        if return_to == "game":
            self.replay_backup = {
                "state": self.state, "mode": self.mode, "local_side": self.local_side,
                "message": self.message, "net_status": self.net_status,
            }
        else:
            self.replay_backup = None
        self.replay_record = record
        self.replay_states = states
        self.replay_index = 0
        self.replay_playing = False
        self.replay_next_time = 0.0
        self.replay_notice = ""
        self.replay_return = return_to
        self.scene = "replay"
        self.buttons = []
        self.selected = None
        self.dests = {}
        self.effects = []
        self.last_seen_seq = 0
        self.state = states[0]
        return True

    def start_replay_current(self):
        if self.state is None:
            return
        rec = record_mod.build_record(self.state, self.mode, self.ai_level)
        if rec and rec.get("initial"):
            self.open_replay(rec, return_to="game")
        else:
            self.message = "本局尚未完成双方布阵，暂时没有可回放的棋谱。"

    def leave_replay(self):
        self.replay_playing = False
        if self.replay_return == "game" and self.replay_backup:
            b = self.replay_backup
            self.state = b["state"]
            self.mode = b["mode"]
            self.local_side = b["local_side"]
            self.message = b["message"]
            self.net_status = b["net_status"]
            self.replay_backup = None
            self.scene = "game"
            self.selected = None
            self.dests = {}
            self.effects = []
            if self.state is not None:
                self.last_seen_seq = self.state.action_seq
            return
        self.state = None
        self.selected = None
        self.dests = {}
        self.effects = []
        self.record_rows = record_mod.list_saved_records(8)
        self.scene = "records"

    def set_replay_index(self, idx, animate=True):
        if not self.replay_states:
            return
        idx = max(0, min(int(idx), len(self.replay_states) - 1))
        self.replay_index = idx
        self.state = self.replay_states[idx]
        self.selected = None
        self.dests = {}
        self.effects = []
        if animate and idx > 0 and self.state.last_action:
            self.spawn_effect(self.state.last_action)
        if idx >= len(self.replay_states) - 1:
            self.replay_playing = False

    def toggle_replay(self):
        if not self.replay_states:
            return
        if self.replay_playing:
            self.replay_playing = False
            return
        if self.replay_index >= len(self.replay_states) - 1:
            self.set_replay_index(0, animate=False)
        self.replay_playing = True
        self.replay_next_time = time.time() + 0.25
        self.replay_notice = ""

    def update_replay(self):
        if not self.replay_playing or not self.replay_states:
            return
        now = time.time()
        if now < self.replay_next_time:
            return
        if self.replay_index >= len(self.replay_states) - 1:
            self.replay_playing = False
            return
        self.set_replay_index(self.replay_index + 1)
        self.replay_next_time = now + 0.85

    def _ask_save_path(self, default_name):
        try:
            import tkinter as tk
            from tkinter import filedialog
            root = tk.Tk()
            root.withdraw()
            root.attributes("-topmost", True)
            initial_dir = os.path.join(os.path.expanduser("~"), "Documents")
            if not os.path.isdir(initial_dir):
                initial_dir = os.path.expanduser("~")
            path = filedialog.asksaveasfilename(
                title="导出棋谱",
                initialdir=initial_dir,
                initialfile=default_name,
                defaultextension=".txt",
                filetypes=[("棋谱文本", "*.txt"), ("所有文件", "*.*")],
                parent=root,
            )
            root.destroy()
            return path or None
        except Exception:
            return None

    def _export_record(self, record):
        if not record:
            return False
        stamp = time.strftime("%Y%m%d_%H%M")
        path = self._ask_save_path(f"河岸风云_棋谱_{stamp}.txt")
        if not path:
            return False
        try:
            record_mod.export_score_text(record, path)
        except Exception as e:
            notice = f"导出失败：{e}"
            if self.scene == "replay":
                self.replay_notice = notice
            else:
                self.message = notice
            return False
        notice = f"棋谱已导出：{os.path.basename(path)}"
        if self.scene == "replay":
            self.replay_notice = notice
        else:
            self.message = notice
        return True

    def export_current_record(self):
        if self.state is None:
            return False
        rec = record_mod.build_record(self.state, self.mode, self.ai_level)
        return self._export_record(rec)

    def export_replay_record(self):
        return self._export_record(self.replay_record)

    def draw_record_select(self):
        """棋谱复盘列表：展示最近自动保存的棋谱，点击进入回放 / 导出。"""
        self.screen.fill(C_BG)
        self.menu_buttons = []
        self.draw_eyebrow("GAME RECORDS  ·  REPLAY & EXPORT", 24)
        self.text("棋谱复盘 · 回放与导出", self.f_h1, C_TEXT, SW // 2, 52, center=True)
        self.text("每一局结束后自动保存每一步走法；点开任意棋谱即可逐步回看、自动播放或导出 .txt 棋谱",
                  self.f_small, C_SUB, SW // 2, 94, center=True)
        pygame.draw.line(self.screen, C_LINE, (68, 128), (SW - 68, 128), 1)

        rows = self.record_rows
        if not rows:
            card = pygame.Rect((SW - 680) // 2, 205, 680, 232)
            self.card(card, fill=C_CARD, border=C_LINE, radius=18, shadow=True)
            pygame.draw.rect(self.screen, C_ACCENT_SOFT, (card.centerx - 24, card.y + 34, 48, 48), border_radius=14)
            self.draw_mode_icon(card.centerx, card.y + 58, "records", C_ACCENT)
            self.text("还没有保存的棋谱", self.f_h2, C_TEXT, card.centerx, card.y + 96, center=True)
            self.text("完成一局对战后会自动保存；对局结束时也可点「复盘本局」立即回看。",
                      self.f_small, C_SUB, card.centerx, card.y + 136, center=True)
            self.text("当前版本 v1.4.1 · 全键盘操作与主菜单快捷键指引",
                      self.f_tiny, (152, 150, 143), card.centerx, card.y + 174, center=True)
        else:
            shown = rows[:6]
            self.text(f"最近保存的棋谱（显示最近 {len(shown)} 局）", self.f_small, C_SUB, 254, 142)
            top, rh, gap, rw = 170, 76, 9, 672
            x0 = (SW - rw) // 2
            for i, row in enumerate(shown):
                rec = row["record"]
                r = pygame.Rect(x0, top + i * (rh + gap), rw, rh)
                hover = r.collidepoint(self.mouse_pos)
                self.card(r, fill=C_CARD, border=C_ACCENT_LINE if hover else C_LINE,
                          radius=14, shadow=hover, width=1)
                if hover:
                    pygame.draw.rect(self.screen, C_ACCENT, (r.x, r.y + 15, 3, rh - 30), border_radius=2)
                mode_cn = rec.get("mode_cn") or "对局"
                if rec.get("mode") == "single" and rec.get("ai_level"):
                    mode_cn += f"（难度 {rec['ai_level']} 级）"
                created = (rec.get("created_at") or "")[:16]
                moves_n = len(rec.get("moves") or [])
                result = (rec.get("result") or {}).get("text") or "进行中"
                title = f"{created}  ·  {mode_cn}"
                self.text(self.fit_text(title, self.f_body, rw - 180), self.f_body, C_TEXT, r.x + 24, r.y + 10)
                sub = f"共 {moves_n} 步  ·  {result}"
                self.text(self.fit_text(sub, self.f_small, rw - 180), self.f_small, C_SUB, r.x + 25, r.y + 40)
                if i == 0:
                    self.draw_pill(pygame.Rect(r.right - 138, r.y + 13, 54, 24), "最新",
                                   font=self.f_tiny, bg=C_ACCENT_SOFT, fg=C_ACCENT, border=C_ACCENT_LINE)
                self.text("回放 ›", self.f_small, C_ACCENT if hover else C_SUB, r.right - 22, r.y + 28, right=True)
                self.menu_buttons.append((r, f"rec_open_{i}"))

        back_r = pygame.Rect((SW - 200) // 2, 708, 200, 42)
        self.draw_soft_button(back_r, "返回主菜单", font=self.f_body, tone="neutral")
        self.menu_buttons.append((back_r, "records_back"))
        self.text("棋谱自动保存在本机；导出后可发给朋友或留存复盘。",
                  self.f_tiny, (152, 150, 143), SW // 2, 774, center=True)

    def draw_replay(self):
        """棋谱回放界面：复用棋盘，只通过右侧控制栏切换步骤，不响应棋盘落子。"""
        self.screen.fill(C_BG)
        self.buttons = []
        self.selected = None
        self.dests = {}
        if self.state is None:
            self.text("没有可回放的棋谱", self.f_h1, C_TEXT, SW // 2, SH // 2 - 20, center=True)
            return
        self.draw_board()
        self.draw_replay_sidebar()

    def draw_replay_sidebar(self):
        rec = self.replay_record
        states = self.replay_states
        idx = self.replay_index
        total = max(0, len(states) - 1)
        st = self.state
        s = self.screen
        x = SX
        panel = pygame.Rect(SX - 14, 8, SW - SX + 6, SH - 16)
        self.card(panel, fill=C_CARD, border=C_LINE, radius=22, shadow=True)

        # 标题 + 步数胶囊
        pygame.draw.rect(s, C_ACCENT, (x, 27, 3, 18), border_radius=2)
        self.text("棋谱复盘", self.f_h2, C_TEXT, x + 12, 22)
        self.draw_pill(pygame.Rect(SW - 134, 22, 108, 28), f"{idx} / {total} 步",
                       font=self.f_tiny, bg=C_ACCENT_SOFT, fg=C_ACCENT, border=C_ACCENT_LINE)

        mode_cn = rec.get("mode_cn") or "对局"
        if rec.get("mode") == "single" and rec.get("ai_level"):
            mode_cn += f"（难度 {rec['ai_level']} 级）"
        result_text = (rec.get("result") or {}).get("text") or "进行中"
        self.text(self.fit_text(mode_cn, self.f_small, 436), self.f_small, C_SUB, x, 56)
        self.text(self.fit_text(f"结果：{result_text}", self.f_label, 436), self.f_label, C_ACCENT, x, 80)

        # 当前一步卡片
        card_r = pygame.Rect(x, 104, 436, 86)
        self.card(card_r, fill=C_PANEL, border=C_LINE, radius=12, shadow=False)
        if idx == 0:
            title = "初始局面"
            detail = "布阵完成，白方先手。点「下一步」或「播放」开始回看。"
        else:
            mv = (rec.get("moves") or [])[idx - 1]
            side_cn = {"white": "白方", "black": "黑方", "both": "双方"}.get(mv.get("side"), "")
            title = f"第 {idx} 步" + (f" · {side_cn}" if side_cn else "")
            detail = mv.get("text") or ""
        self.text(title, self.f_label, C_ACCENT, x + 14, 114)
        self.text(self.fit_text(detail, self.f_small, 408), self.f_small, C_TEXT, x + 14, 142)

        # 走法列表
        self.text("走法列表（点击可跳到该步）", self.f_tiny, C_SUB, x, 202)
        moves = rec.get("moves") or []
        max_rows, row_h = 13, 23
        start = 0
        if len(moves) > max_rows:
            start = max(0, min(idx - max_rows // 2, len(moves) - max_rows))
        rows_y = 224
        for line_i in range(max_rows):
            mi = start + line_i
            if mi >= len(moves):
                break
            ply = mi + 1
            mv = moves[mi]
            rr = pygame.Rect(x, rows_y + line_i * row_h, 436, row_h)
            selected = (ply == idx)
            hover = rr.collidepoint(self.mouse_pos)
            if selected:
                pygame.draw.rect(s, C_ACCENT_SOFT, rr, border_radius=7)
                pygame.draw.rect(s, C_ACCENT, (rr.x + 2, rr.y + 5, 3, rr.h - 10), border_radius=2)
            elif hover:
                pygame.draw.rect(s, C_SAND, rr, border_radius=7)
            label = f"{ply:>3}. {mv.get('text', '')}"
            col = C_ACCENT if selected else (C_TEXT if hover else C_INK_SOFT)
            self.text(self.fit_text(label, self.f_small, 424), self.f_small, col, rr.x + 10, rr.y + 1)
            self.buttons.append((rr, f"rep_goto_{ply}", True))

        # 分割线
        pygame.draw.line(s, C_LINE, (x, 540), (SW - 26, 540), 1)

        # 回放控制
        prev_ok = idx > 0
        next_ok = idx < total
        if self.replay_playing:
            toggle_label = "暂停"
        elif idx >= total and total > 0:
            toggle_label = "重新播放"
        else:
            toggle_label = "播放"
        self.add_soft_button("rep_prev", (x, 552, 140, 44), "上一步", enabled=prev_ok,
                             font=self.f_small, tone="neutral")
        self.add_button("rep_toggle", (x + 148, 552, 140, 44), toggle_label,
                        enabled=total > 0, color=C_ACCENT, font=self.f_body)
        self.add_soft_button("rep_next", (x + 296, 552, 140, 44), "下一步", enabled=next_ok,
                             font=self.f_small, tone="neutral")
        self.add_soft_button("rep_start", (x, 606, 214, 38), "回到开局", enabled=prev_ok,
                             font=self.f_small, tone="neutral")
        self.add_soft_button("rep_end", (x + 222, 606, 214, 38), "跳到终局", enabled=next_ok,
                             font=self.f_small, tone="neutral")
        self.add_soft_button("rep_export", (x, 654, 436, 44), "导出棋谱（.txt）", enabled=True,
                             font=self.f_body, tone="accent")
        self.add_soft_button("rep_back", (x, 708, 436, 38), "返回", enabled=True,
                             font=self.f_small, tone="neutral")

        # 导出提示 / 快捷键说明
        if self.replay_notice:
            self.draw_wrapped(self.replay_notice, self.f_small, C_ACCENT, x, 756, 436, 22)
        else:
            self.text("快捷键：空格 播放 / 暂停  ·  ← / → 单步回看", self.f_tiny, C_SUB, x, 760)
            self.text("回放只读取棋谱，不会改动原对局或保存文件。", self.f_tiny, C_SUB, x, 784)
            if idx == total and total > 0:
                self.text("已到终局：可点「重新播放」或「导出棋谱」留存本局。",
                          self.f_tiny, C_ACCENT, x, 808)

    # ================= 开局 =================
    def new_game(self, mode):
        self.mode = mode
        self.state = GameState()
        self.selected = None
        self.dests = {}
        self.setup_kind = "QUEEN"
        self.message = ""
        self.ai_next_time = 0.0
        self.ai_thinking = False
        self.awaiting = False
        self.pending_request = None
        self.net_status = ""
        self.effects = []
        self.last_seen_seq = 0
        self.record_saved = False
        self.record_save_path = ""
        self.kb_cursor = None
        if mode == "single":
            self.local_side = "white"
        elif mode == "hotseat":
            self.local_side = None
        elif mode == "host":
            self.local_side = "white"
            self.net = NetSession()
            self.net.host(50007)
            self.net_status = f"房间已创建：{local_ip()}:50007，等待对方加入…"
        elif mode == "client":
            self.local_side = "black"
            self.state = None
            self.net_status = "正在连接主机…"
        self.scene = "game"

    def reset_round_state(self, message=""):
        """只重置棋局，不关闭或重建联机连接（用于再来一局）。"""
        self.state = GameState()
        self.selected = None
        self.dests = {}
        self.setup_kind = "QUEEN"
        self.message = message
        self.ai_next_time = 0.0
        self.ai_thinking = False
        self.awaiting = False
        self.pending_request = None
        self.effects = []
        self.last_seen_seq = 0
        self.record_saved = False
        self.record_save_path = ""
        self.kb_cursor = None

    def restart_game(self):
        """再来一局：单机/双人直接重开；联机通过同一连接由主机重置并同步。"""
        if self.mode in ("single", "hotseat"):
            self.reset_round_state("已重新开局，请白方先布阵")
            return
        if self.mode == "host":
            connected = bool(self.net and self.net.connected)
            self.reset_round_state("已重新开局，请白方先布阵")
            if connected:
                self.net_status = "已重新开局，等待对方布阵…"
                self.broadcast_state()
            else:
                self.net_status = "已重新开局，等待对方加入…"
            return
        if self.mode == "client":
            if self.net and self.net.connected:
                if self.awaiting:
                    return
                self.net.send({"type": "rematch"})
                self.awaiting = True
                self.message = "已请求再来一局，等待主机重新开局…"
            else:
                self.message = "对方已断开连接，无法再来一局"

    def can_control(self, side):
        if self.mode == "tutorial":
            return side == "white"
        if self.mode == "hotseat":
            return True
        if self.mode == "single":
            return side == "white"
        if self.mode == "host":
            return side == "white"
        if self.mode == "client":
            return side == "black" and not self.awaiting
        return False

    def do_action(self, action):
        """发起一个动作（本地或联机）"""
        if self.state is None:
            return
        if self.scene == "tutorial":
            if not self.tutorial_validate_action(action):
                return
            ok, msg = self.state.apply(action)
            if not ok:
                self.tutorial_set_feedback("warn", "这一步暂时走不了，请按提示再试一次。")
                return
            self.message = msg
            self.selected = None
            self.dests = {}
            self.on_state_changed()
            # 教学里白方每完成一手，黑方自动待命，方便连续学习下一手
            if self.state.phase == "play" and self.state.turn == "black":
                self.state.apply({"type": "stay"})
            self.tutorial_after_action(action)
            return
        if self.mode == "client":
            if self.awaiting:
                return
            self.net.send({"type": "action", "action": action})
            self.awaiting = True
            return
        ok, msg = self.state.apply(action)
        self.message = msg
        self.selected = None
        self.dests = {}
        if ok and self.mode == "host":
            self.broadcast_state()
        if ok:
            self.on_state_changed()
            self.after_local_action()

    def after_local_action(self):
        st = self.state
        if self.mode == "single":
            if st.phase == "setup_black":
                self.ai_auto_setup("black")
                self.ai_thinking = False
            elif st.phase == "play" and st.turn == "black" and st.winner is None:
                delay = AI_THINK_TIME.get(self.ai_level, 1.0)
                self.ai_thinking = True
                self.ai_next_time = time.time() + delay
                if self.ai_level >= 3:
                    self.message = f"电脑（{self.ai_level} 级）正在思考…"
                else:
                    self.message = "电脑行动中…"

    def ai_auto_setup(self, side):
        for act in ai_mod.choose_setup_actions(side, self.ai_level):
            self.state.apply(act)
        self.state.apply({"type": "setup_done"})
        self.message = "黑方（电脑）已完成布阵，白方先手。"

    def broadcast_state(self):
        if self.net and self.net.connected:
            self.net.send({"type": "state", "state": self.state.to_dict()})

    # ================= 对局请求：重开 / 求和 / 认输（均需对方同意） =================
    def request_action_enabled(self):
        st = self.state
        if st is None or st.phase != "play" or st.winner is not None:
            return False
        if self.scene != "game" or self.mode not in ("single", "hotseat", "host", "client"):
            return False
        if self.pending_request is not None or self.awaiting:
            return False
        return self.can_control(st.turn)

    def request_match_action(self, kind):
        """发起「重开 / 求和 / 认输」请求；对方同意后才生效。"""
        if kind not in REQUEST_CN:
            return
        st = self.state
        if st is None or st.phase != "play" or st.winner is not None:
            return
        if self.pending_request is not None:
            self.message = "已有待处理的对局请求，请先同意或拒绝。"
            return
        if self.mode == "single":
            if st.turn != "white":
                self.message = "请等电脑行动结束后再发起请求。"
                return
            ok_ai, why = ai_mod.decide_request(kind, st, "black", self.ai_level)
            responder = f"电脑（{self.ai_level}级）"
            self.apply_request_outcome(kind, "white", ok_ai, responder=responder,
                                       decline_msg=why, broadcast=False)
            return
        if self.mode == "hotseat":
            side = st.turn
            other = "black" if side == "white" else "white"
            self.pending_request = {"kind": kind, "from": side, "outgoing": False}
            self.selected = None
            self.dests = {}
            self.message = f"{SIDE_CN[side]}请求{REQUEST_CN[kind]}，请{SIDE_CN[other]}点击同意或拒绝"
            return
        if self.mode in ("host", "client"):
            if not self.net or not self.net.connected:
                self.message = "对方尚未连接，无法发起请求。"
                return
            side = self.local_side
            if side != st.turn:
                self.message = "请轮到自己行动时再发起请求。"
                return
            self.pending_request = {"kind": kind, "from": side, "outgoing": True}
            self.selected = None
            self.dests = {}
            self.net.send({"type": "request", "kind": kind, "from": side})
            if self.mode == "client":
                self.awaiting = True
                self.message = f"已请求{REQUEST_CN[kind]}，等待主机确认…"
            else:
                self.message = f"已请求{REQUEST_CN[kind]}，等待对方同意…"
            return

    def apply_request_outcome(self, kind, from_side, accepted, responder, decline_msg=None, broadcast=False):
        st = self.state
        if st is None or kind not in REQUEST_CN:
            return
        if not accepted:
            st.add_log(f"{SIDE_CN[from_side]}请求{REQUEST_CN[kind]}，{responder}拒绝，对局继续")
            self.message = decline_msg or f"{responder}拒绝了{REQUEST_CN[kind]}请求，对局继续。"
            if broadcast and self.mode == "host":
                self.broadcast_state()
            return
        if kind == "restart":
            msg = f"{responder}同意重开：已重新开局，请白方先布阵"
            self.reset_round_state(msg)
            self.state.add_log(msg)
            if broadcast and self.mode == "host":
                if self.net and self.net.connected:
                    self.net_status = "已重新开局，等待对方布阵…"
                self.broadcast_state()
            return
        if kind == "surrender":
            st.add_log(f"{responder}同意认输请求")
            ok, _ = st.end_by_surrender(from_side)
            if ok:
                self.message = f"{responder}同意认输：{SIDE_CN[from_side]}认输，{SIDE_CN[st.winner]}获胜"
            self.selected = None
            self.dests = {}
        elif kind == "draw":
            ok, _ = st.end_by_draw()
            if ok:
                self.message = f"{responder}同意和棋：平局"
            self.selected = None
            self.dests = {}
        if broadcast and self.mode == "host":
            self.broadcast_state()
        self.on_state_changed()

    def _other_side(self, side):
        return "black" if side == "white" else "white"

    def answer_request(self, accepted):
        """回应对方发来的重开 / 求和 / 认输请求。"""
        pr = self.pending_request
        if not pr or pr.get("outgoing"):
            return
        kind = pr["kind"]
        from_side = pr["from"]
        other = self._other_side(from_side)
        if self.mode == "hotseat":
            self.pending_request = None
            self.apply_request_outcome(kind, from_side, accepted, responder=SIDE_CN[other],
                                       decline_msg=f"{SIDE_CN[other]}拒绝了{REQUEST_CN[kind]}请求，对局继续。",
                                       broadcast=False)
            return
        if self.mode == "client":
            self.pending_request = None
            if self.net and self.net.connected:
                self.awaiting = True
                self.net.send({"type": "request_response", "kind": kind, "accepted": bool(accepted)})
                self.message = f"已{'同意' if accepted else '拒绝'}{REQUEST_CN[kind]}请求，等待主机同步…"
            else:
                self.awaiting = False
                self.message = "对方已断开连接"
            return
        if self.mode == "host":
            self.pending_request = None
            self.host_resolve_request(kind, from_side, accepted)

    def host_resolve_request(self, kind, from_side, accepted):
        """主机作为权威端：把请求结果同步给客户端，并执行同意后的结果。"""
        if self.net and self.net.connected:
            self.net.send({"type": "request_result", "kind": kind,
                           "accepted": bool(accepted), "from": from_side})
        responder = SIDE_CN[self._other_side(from_side)]
        self.apply_request_outcome(kind, from_side, accepted, responder=responder,
                                   decline_msg=f"{responder}拒绝了{REQUEST_CN[kind]}请求，对局继续。",
                                   broadcast=True)

    # ================= v1.4.1 全键盘操作 =================
    def _digit(self, key):
        if pygame.K_1 <= key <= pygame.K_9:
            return key - pygame.K_0
        if pygame.K_KP1 <= key <= pygame.K_KP9:
            return key - pygame.K_KP0
        return None

    def _toggle_shortcuts(self):
        self.show_shortcuts = not self.show_shortcuts

    def ensure_board_cursor(self):
        """键盘光标若尚未初始化，落在当前行动方的己方半区中心附近。"""
        valid = set(GRID_INDEX.keys()) | set(CANNON_BY_ID.keys())
        if self.kb_cursor in valid:
            return self.kb_cursor
        side = None
        if self.state is not None:
            side = self.setup_side_now() or self.state.turn
        self.kb_cursor = "c6" if side == "black" else "h6"
        return self.kb_cursor

    def _move_board_cursor(self, key):
        if self.state is None:
            return
        node = self.ensure_board_cursor()
        if node in CANNON_BY_ID:
            cx, cy = node_xy(node)
            best = None
            for n in GRID_INDEX:
                nx, ny = node_xy(n)
                d = (nx - cx) ** 2 + (ny - cy) ** 2
                if best is None or d < best[0]:
                    best = (d, n)
            node = best[1]
        ci, ri = GRID_INDEX[node]
        if key == pygame.K_LEFT:
            ci = max(0, ci - 1)
        elif key == pygame.K_RIGHT:
            ci = min(len(COLS) - 1, ci + 1)
        elif key == pygame.K_UP:
            ri = min(len(ROWS) - 1, ri + 1)
        elif key == pygame.K_DOWN:
            ri = max(0, ri - 1)
        else:
            return
        self.kb_cursor = f"{COLS[ci]}{ROWS[ri]}"

    def _cycle_cannons(self):
        ids = [c["id"] for c in CANNONS]
        if self.kb_cursor in ids:
            idx = (ids.index(self.kb_cursor) + 1) % len(ids)
        else:
            idx = 0
        self.kb_cursor = ids[idx]

    def _cycle_setup_kind(self, back=False):
        st = self.state
        if st is None:
            return
        side = self.setup_side_now()
        rem = st.remaining_kinds(side) if side else {}
        kinds = [k for k in PIECE_COUNT if rem.get(k, 0) > 0] or list(PIECE_COUNT)
        if self.setup_kind in kinds:
            idx = kinds.index(self.setup_kind)
        else:
            idx = 0 if not back else len(kinds) - 1
        if self.setup_kind in kinds:
            idx = (idx - 1 if back else idx + 1) % len(kinds)
        self.setup_kind = kinds[idx]
        self.message = f"当前兵种：{PIECE_CN[self.setup_kind]}（剩余 {rem.get(self.setup_kind, 0)}）"

    def _cycle_tab(self, back=False):
        """Tab：布阵切兵种；对弈切己方棋子 / 合法落点 / 可降落机场。"""
        st = self.state
        if st is None:
            return
        if st.phase in ("setup_white", "setup_black"):
            self._cycle_setup_kind(back)
            return
        if st.phase != "play":
            return
        if not self.can_control(st.turn):
            return
        air = st.airborne_piece(st.turn)
        if air is not None:
            choices = sorted(st.legal_landings(), key=lambda n: (node_xy(n)[1], node_xy(n)[0]))
            if not choices:
                return
            idx = choices.index(self.kb_cursor) if self.kb_cursor in choices else (-1 if not back else 0)
            self.kb_cursor = choices[(idx - 1 if back else idx + 1) % len(choices)]
            return
        if self.selected is not None and self.dests:
            choices = sorted(self.dests.keys(), key=lambda n: (node_xy(n)[1], node_xy(n)[0]))
            idx = choices.index(self.kb_cursor) if self.kb_cursor in choices else (-1 if not back else 0)
            self.kb_cursor = choices[(idx - 1 if back else idx + 1) % len(choices)]
            return
        forced = st.forced_dismount(st.turn)
        if forced is not None:
            nodes = [forced]
        else:
            urgent = st.must_exit_safe_now(st.turn)
            if urgent:
                nodes = [q["node"] for q in urgent]
            else:
                nodes = [p["node"] for p in st.pieces
                         if p.get("node") and not p.get("dead") and p["side"] == st.turn
                         and p["kind"] in MOVABLE]
        if not nodes:
            return
        nodes = sorted(set(nodes), key=lambda n: (node_xy(n)[1], node_xy(n)[0]))
        cur = self.kb_cursor if self.kb_cursor in nodes else None
        if cur is None:
            self.ensure_board_cursor()
            cx, cy = node_xy(self.kb_cursor)
            idx = min(range(len(nodes)), key=lambda i: (node_xy(nodes[i])[0] - cx) ** 2 + (node_xy(nodes[i])[1] - cy) ** 2)
            if back:
                idx = (idx - 1) % len(nodes)
        else:
            idx = (nodes.index(cur) - 1 if back else nodes.index(cur) + 1) % len(nodes)
        target = nodes[idx]
        self.kb_cursor = target
        self.click_play(node_xy(target))

    def _kb_enter(self):
        st = self.state
        if st is None or self.scene not in ("game", "tutorial"):
            return
        node = self.ensure_board_cursor()
        pos = node_xy(node)
        if self.scene == "tutorial":
            if self.tut_finished or self.tut_done or st.phase != "play":
                return
            step = self.tutorial_step()
            if step.get("kind") == "quiz":
                return
            stage = tutorial_mod.stage_at(step, self.tut_stage)
            expected = stage.get("expect") or (None, None, None)
            clicked = self.hit_node(pos)
            if expected[0] == "find":
                self.tutorial_after_click(clicked)
                return
            self.click_play(pos)
            self.tutorial_after_click(clicked)
            return
        if self.pending_request is not None:
            return
        if st.phase in ("setup_white", "setup_black"):
            self.click_setup(pos)
        elif st.phase == "play":
            self.click_play(pos)

    def _kb_fire(self):
        st = self.state
        if st is None or st.phase != "play" or self.pending_request is not None:
            return
        if not self.can_control(st.turn):
            return
        node = self.kb_cursor
        if self.selected in CANNON_BY_ID and st.can_fire(self.selected):
            self.on_button("fire")
            return
        if node in CANNON_BY_ID and st.can_fire(node):
            self.selected = node
            self.dests = st.legal_dests(node)
            self.on_button("fire")
            return
        self.message = "请先用方向键 / C 选到己方炮台棋子，再按 F 开炮。"

    def _kb_takeoff(self):
        st = self.state
        if st is None or st.phase != "play" or self.pending_request is not None:
            return
        if not self.can_control(st.turn):
            return
        node = self.kb_cursor
        if self.selected and st.can_takeoff(self.selected):
            self.on_button("takeoff")
            return
        if node and st.can_takeoff(node):
            self.selected = node
            self.dests = st.legal_dests(node)
            self.on_button("takeoff")
            return
        self.message = "请先选中停在己方机场的棋子（王不能乘机），再按 T 起飞。"

    def _kb_stay(self):
        st = self.state
        if st is None or st.phase != "play" or self.pending_request is not None:
            return
        if not self.can_control(st.turn):
            return
        self.on_button("stay")

    def on_key_menu(self, key, mod):
        items = self.menu_items()
        d = self._digit(key)
        if d and 1 <= d <= len(items):
            self.menu_click(items[d - 1][0])
        elif key == pygame.K_g:
            self.menu_click("net_guide")
        elif key == pygame.K_q:
            self.menu_click("quit")

    def on_key_difficulty(self, key, mod):
        d = self._digit(key)
        if d and 1 <= d <= 8:
            self.menu_click(f"level_{d}")
        elif key == pygame.K_ESCAPE:
            self.scene = "menu"

    def on_key_tutorial_select(self, key, mod):
        d = self._digit(key)
        if d and 1 <= d <= len(tutorial_mod.LEVEL_ORDER):
            self.menu_click(f"tut_level_{tutorial_mod.LEVEL_ORDER[d - 1]}")
        elif key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
            self.scene = "menu"

    def on_key_netguide(self, key, mod):
        if key == pygame.K_d:
            self.open_url(NET_DOWNLOAD_URL)
        elif key == pygame.K_o:
            self.open_url(NET_TUTORIAL_URL)
        elif key == pygame.K_c:
            self.copy_fw_command()
        elif key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
            self.leave_net_guide()

    def on_key_records(self, key, mod):
        d = self._digit(key)
        if d and 1 <= d <= len(self.record_rows):
            self.menu_click(f"rec_open_{d - 1}")
        elif key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
            self.scene = "menu"

    def on_key_replay(self, key, mod):
        if key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
            self.leave_replay()
        elif key in (pygame.K_SPACE, pygame.K_p):
            self.toggle_replay()
        elif key in (pygame.K_LEFT, pygame.K_a):
            self.replay_playing = False
            self.set_replay_index(self.replay_index - 1)
        elif key in (pygame.K_RIGHT, pygame.K_d):
            self.replay_playing = False
            self.set_replay_index(self.replay_index + 1)
        elif key == pygame.K_HOME:
            self.replay_playing = False
            self.set_replay_index(0)
        elif key == pygame.K_END:
            self.replay_playing = False
            self.set_replay_index(len(self.replay_states) - 1)
        elif key == pygame.K_r:
            self.replay_playing = False
            self.set_replay_index(0, animate=False)
            self.toggle_replay()
        elif key == pygame.K_e:
            self.export_replay_record()

    def on_key_tutorial(self, key, mod):
        if key == pygame.K_ESCAPE:
            self.open_tutorial_select()
            return
        if key == pygame.K_m:
            self.tutorial_back_to_menu()
            return
        if key in (pygame.K_n, pygame.K_PAGEDOWN):
            self.tutorial_next()
            return
        if key in (pygame.K_p, pygame.K_PAGEUP):
            self.tutorial_prev()
            return
        if key == pygame.K_r:
            self.tutorial_restart_step()
            return
        if self.tut_finished or self.state is None:
            return
        step = self.tutorial_step()
        if step.get("kind") == "quiz":
            options = step.get("options", [])
            idx = None
            d = self._digit(key)
            if d and 1 <= d <= len(options):
                idx = d - 1
            elif pygame.K_a <= key <= pygame.K_d:
                cand = key - pygame.K_a
                if 0 <= cand < len(options):
                    idx = cand
            if idx is not None:
                self.tutorial_answer(idx)
            return
        if key in (pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT):
            self._move_board_cursor(key)
        elif key == pygame.K_TAB:
            self._cycle_tab(bool(mod & pygame.KMOD_SHIFT))
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            self._kb_enter()
        elif key == pygame.K_f:
            self._kb_fire()
        elif key == pygame.K_t:
            self._kb_takeoff()
        elif key == pygame.K_s:
            self._kb_stay()

    def on_key_game(self, key, mod):
        st = self.state
        if st is None:
            return
        phase = st.phase
        is_setup = phase in ("setup_white", "setup_black")
        if key in (pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT):
            self._move_board_cursor(key)
            return
        if is_setup:
            d = self._digit(key)
            if d and 1 <= d <= len(PIECE_COUNT):
                self.setup_kind = list(PIECE_COUNT.keys())[d - 1]
                side = self.setup_side_now()
                rem = st.remaining_kinds(side).get(self.setup_kind, 0) if side else 0
                self.message = f"当前兵种：{PIECE_CN[self.setup_kind]}（剩余 {rem}）"
                return
            if key == pygame.K_TAB:
                self._cycle_tab(bool(mod & pygame.KMOD_SHIFT))
            elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self._kb_enter()
            elif key in (pygame.K_DELETE, pygame.K_BACKSPACE):
                node = self.ensure_board_cursor()
                side = self.setup_side_now()
                p = st.piece_at(node) if node in GRID_INDEX else None
                if side and p is not None and p["side"] == side and self.can_control(side):
                    self.do_action({"type": "unplace", "node": node})
            elif key == pygame.K_r:
                self.random_setup()
            elif key == pygame.K_f:
                self.on_button("setup_done")
            elif key == pygame.K_g:
                self.open_net_guide(True)
            elif key in (pygame.K_b, pygame.K_ESCAPE):
                self.back_to_menu()
            return
        if phase == "over":
            if key in (pygame.K_r, pygame.K_RETURN, pygame.K_KP_ENTER):
                self.restart_game()
            elif key == pygame.K_v:
                self.start_replay_current()
            elif key == pygame.K_e:
                self.export_current_record()
            elif key == pygame.K_g:
                self.open_net_guide(True)
            elif key in (pygame.K_b, pygame.K_ESCAPE):
                self.back_to_menu()
            return
        if phase != "play":
            return
        if self.pending_request is not None:
            pr = self.pending_request
            if not pr.get("outgoing"):
                if key == pygame.K_y:
                    self.answer_request(True)
                elif key == pygame.K_n:
                    self.answer_request(False)
            return
        if key == pygame.K_c:
            self._cycle_cannons()
        elif key == pygame.K_TAB:
            self._cycle_tab(bool(mod & pygame.KMOD_SHIFT))
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            self._kb_enter()
        elif key == pygame.K_f:
            self._kb_fire()
        elif key == pygame.K_t:
            self._kb_takeoff()
        elif key == pygame.K_s:
            self._kb_stay()
        elif key == pygame.K_r:
            if self.can_control(st.turn):
                self.request_match_action("restart")
        elif key == pygame.K_d:
            if self.can_control(st.turn):
                self.request_match_action("draw")
        elif key == pygame.K_u:
            if self.can_control(st.turn):
                self.request_match_action("surrender")
        elif key == pygame.K_g:
            self.open_net_guide(True)
        elif key == pygame.K_b:
            self.back_to_menu()
        elif key == pygame.K_ESCAPE:
            if self.selected is not None or self.dests:
                self.selected = None
                self.dests = {}
            else:
                self.back_to_menu()

    # ================= 事件 =================
    def on_event(self, ev):
        if ev.type == pygame.KEYDOWN:
            key, mod = ev.key, getattr(ev, "mod", 0)
            if self.show_shortcuts:
                if key in (pygame.K_F1, pygame.K_ESCAPE, pygame.K_RETURN,
                           pygame.K_KP_ENTER, pygame.K_SPACE, pygame.K_SLASH):
                    self.show_shortcuts = False
                return
            if key == pygame.K_F1 or key == pygame.K_SLASH:
                self._toggle_shortcuts()
                return
            if self.scene == "replay":
                self.on_key_replay(key, mod)
            elif self.scene == "menu":
                self.on_key_menu(key, mod)
            elif self.scene == "difficulty":
                self.on_key_difficulty(key, mod)
            elif self.scene == "tutorial_select":
                self.on_key_tutorial_select(key, mod)
            elif self.scene == "netguide":
                self.on_key_netguide(key, mod)
            elif self.scene == "records":
                self.on_key_records(key, mod)
            elif self.scene == "tutorial":
                self.on_key_tutorial(key, mod)
            else:
                self.on_key_game(key, mod)
            return
        if ev.type == pygame.MOUSEBUTTONDOWN:
            if self.show_shortcuts:
                if ev.button == 1:
                    self.on_click(self.to_logical(ev.pos))
                return
            if ev.button == 1:
                self.on_click(self.to_logical(ev.pos))
            elif ev.button == 3:
                self.selected = None
                self.dests = {}

    def back_to_menu(self):
        if self.net:
            try:
                self.net.close()
            except Exception:
                pass
        self.net = None
        self.state = None
        self.pending_request = None
        self.awaiting = False
        self.kb_cursor = None
        self.scene = "menu"

    def on_click(self, pos):
        if self.show_shortcuts:
            if self.shortcut_close_rect and self.shortcut_close_rect.collidepoint(pos):
                self.show_shortcuts = False
            elif self.shortcut_panel_rect and not self.shortcut_panel_rect.collidepoint(pos):
                self.show_shortcuts = False
            return
        if self.scene in ("menu", "difficulty", "netguide", "tutorial_select", "records"):
            for r, key in self.menu_buttons:
                if r.collidepoint(pos):
                    self.menu_click(key)
                    break
            return
        if self.scene == "replay":
            for rect, key, enabled in self.buttons:
                if enabled and rect.collidepoint(pos):
                    self.on_button(key)
                    return
            return
        if self.scene == "tutorial":
            for rect, key, enabled in self.buttons:
                if enabled and rect.collidepoint(pos):
                    self.on_button(key)
                    return
            if not self.tut_finished and self.state is not None and self.state.phase == "play":
                step = self.tutorial_step()
                if step.get("kind") == "quiz":
                    return
                stage = tutorial_mod.stage_at(step, self.tut_stage)
                expected = stage.get("expect") or (None, None, None)
                clicked = self.hit_node(pos)
                if expected[0] == "find":
                    self.tutorial_after_click(clicked)
                    return
                self.click_play(pos)
                self.tutorial_after_click(clicked)
            return
        # 游戏内按钮
        for rect, key, enabled in self.buttons:
            if enabled and rect.collidepoint(pos):
                self.on_button(key)
                return
        if self.state is None:
            return
        if self.pending_request is not None:
            return
        st = self.state
        if st.phase in ("setup_white", "setup_black"):
            self.click_setup(pos)
        elif st.phase == "play":
            self.click_play(pos)

    def menu_click(self, key):
        if key == "quit":
            self.quit_all()
        elif key == "single":
            self.scene = "difficulty"
            self.message = ""
        elif key == "back_menu":
            self.scene = "menu"
        elif key == "net_guide":
            self.open_net_guide(True)
        elif key == "shortcuts":
            self.show_shortcuts = True
        elif key == "tutorial":
            self.open_tutorial_select()
        elif key == "records":
            self.open_records()
        elif key == "records_back":
            self.scene = "menu"
        elif key.startswith("rec_open_"):
            try:
                idx = int(key.split("_")[-1])
            except Exception:
                return
            if 0 <= idx < len(self.record_rows):
                self.open_replay(self.record_rows[idx]["record"], return_to="records")
        elif key.startswith("tut_level_"):
            self.start_tutorial(key[len("tut_level_"):])
        elif key == "tut_prev":
            self.tutorial_prev()
        elif key == "tut_next":
            self.tutorial_next()
        elif key == "tut_restart":
            self.tutorial_restart_step()
        elif key == "tut_back":
            self.tutorial_back_to_menu()
        elif key == "netguide_download":
            self.open_url(NET_DOWNLOAD_URL)
        elif key == "netguide_tutorial":
            self.open_url(NET_TUTORIAL_URL)
        elif key == "netguide_copy_fw":
            self.copy_fw_command()
        elif key == "netguide_back":
            self.leave_net_guide()
        elif key.startswith("level_"):
            try:
                lv = int(key.split("_")[1])
            except Exception:
                return
            if 1 <= lv <= 8:
                self.ai_level = lv
                self.new_game("single")
        elif key == "hotseat":
            self.new_game("hotseat")
        elif key == "host":
            self.new_game("host")
        elif key == "join":
            ip = self.ask_ip()
            if not ip:
                return
            net = NetSession()
            ok, err = net.join(ip, 50007)
            if not ok:
                self.net_status = err
                try:
                    import tkinter.messagebox as mb
                    mb.showerror("连接失败", err)
                except Exception:
                    pass
                return
            self.mode = "client"
            self.local_side = "black"
            self.net = net
            self.state = GameState()
            self.awaiting = False
            self.ai_next_time = 0.0
            self.setup_kind = "QUEEN"
            self.effects = []
            self.last_seen_seq = 0
            self.record_saved = False
            self.record_save_path = ""
            self.net_status = "已连接主机，同步中…"
            self.kb_cursor = None
            self.scene = "game"

    def ask_ip(self):
        try:
            import tkinter as tk
            from tkinter import simpledialog
            root = tk.Tk()
            root.withdraw()
            root.attributes("-topmost", True)
            ip = simpledialog.askstring(
                "加入联机房间",
                "请输入主机 IP：\n· 同一 WiFi：填主机局域网 IP（如 192.168.0.101）\n"
                "· 不同 WiFi：两台电脑先安装免费组网工具，填主机虚拟 IP\n"
                "· 可直接粘贴含端口的地址（如 192.168.0.101:50007）",
                initialvalue="127.0.0.1",
                parent=root,
            )
            root.destroy()
            return ip.strip() if ip else None
        except Exception:
            return None

    # ---- 布阵点击 ----
    def setup_side_now(self):
        if self.state.phase == "setup_white":
            return "white"
        if self.state.phase == "setup_black":
            return "black"
        return None

    def click_setup(self, pos):
        st = self.state
        side = self.setup_side_now()
        if not self.can_control(side):
            self.message = "等待对方布阵…"
            return
        # 兵种托盘区域
        tray = getattr(self, "tray_rects", [])
        for rect, kind in tray:
            if rect.collidepoint(pos):
                self.setup_kind = kind
                return
        node = self.hit_node(pos)
        if node is None:
            return
        occ = st.piece_at(node)
        if occ is not None and occ["side"] == side:
            self.do_action({"type": "unplace", "node": node})
            return
        if node not in setup_allowed(side):
            self.message = "该格不可布阵（己方半区以外，或大本营/营/机场）"
            return
        rem = st.remaining_kinds(side)
        if rem.get(self.setup_kind, 0) <= 0:
            self.message = "该兵种已摆完，请选择其他兵种"
            return
        self.do_action({"type": "place", "kind": self.setup_kind, "node": node})

    # ---- 对弈点击 ----
    def click_play(self, pos):
        st = self.state
        node = self.hit_node(pos)
        if node is None:
            self.selected = None
            self.dests = {}
            return
        if not self.can_control(st.turn):
            return
        # 空中的棋子：点击空机场降落
        if st.airborne_piece(st.turn) is not None:
            if node in st.legal_landings():
                self.do_action({"type": "land", "to": node})
            else:
                self.message = "飞机在空中：请点击任意空机场降落"
            return
        # 如果当前有选中棋子，且点击目标在合法落点里
        if self.selected is not None and node in self.dests:
            action = {"type": "move", "from": self.selected, "to": node}
            self.do_action(action)
            return
        p = st.piece_at(node)
        if p is not None and p["side"] == st.turn:
            if self.selected == node:
                self.selected = None
                self.dests = {}
                return
            must = st.must_exit_safe_now(st.turn)
            if must and node not in {q["node"] for q in must}:
                self.selected = None
                self.dests = {}
                self.message = "有棋子在安全区已停留满5回合，必须先将其移出安全区。"
                return
            d = st.legal_dests(node)
            if p["kind"] in MOVABLE or node in CANNON_BY_ID:
                self.selected = node
                self.dests = d
                if st.safe_turns_of(p) >= SAFE_MAX_TURNS and st.is_safe_zone(node, st.turn):
                    self.message = "安全区已满5回合：必须移出安全区，且该棋子终身不能再进入安全区"
                elif not d:
                    if st.can_fire(node):
                        self.message = "已选中炮台棋子：点击“开炮”或选择下炮台位置"
                    elif node in CANNON_BY_ID:
                        self.message = "已选中炮台棋子：可点击“开炮”或“待命”"
                    elif st.expired_safe_pieces(st.turn):
                        self.message = "安全区棋子已满5回合且出口被堵：请先移开挡路的己方棋子"
                    else:
                        self.message = "该棋子当前没有合法落点，可点击“待命”跳过回合"
                else:
                    self.message = ""
            else:
                self.message = "该棋子不可移动"
        else:
            self.selected = None
            self.dests = {}

    def describe_dest(self, dst, typ):
        """把某个合法落点翻译成侧栏可读说明。"""
        st = self.state
        target = st.piece_at(dst) if st is not None else None
        if typ == "capture" and target is not None:
            return f"吃掉 {SIDE_CN[target['side']]} {PIECE_CN[target['kind']]}"
        if typ == "suicide" and target is not None:
            return f"同归于尽（碰 {SIDE_CN[target['side']]} {PIECE_CN[target['kind']]}）"
        if typ == "flag":
            return "拔旗获胜"
        if typ == "mount":
            return "登上炮台"
        if typ == "dismount":
            return "走下炮台"
        return f"移动到 {dst}"

    def on_button(self, key):
        if key == "back":
            if self.scene == "replay":
                self.leave_replay()
            else:
                self.back_to_menu()
        elif key == "replay":
            self.start_replay_current()
        elif key == "export_record":
            self.export_current_record()
        elif key == "rep_prev":
            self.replay_playing = False
            self.set_replay_index(self.replay_index - 1)
        elif key == "rep_next":
            self.replay_playing = False
            self.set_replay_index(self.replay_index + 1)
        elif key == "rep_toggle":
            self.toggle_replay()
        elif key == "rep_start":
            self.replay_playing = False
            self.set_replay_index(0)
        elif key == "rep_end":
            self.replay_playing = False
            self.set_replay_index(len(self.replay_states) - 1)
        elif key == "rep_export":
            self.export_replay_record()
        elif key == "rep_back":
            self.leave_replay()
        elif key.startswith("rep_goto_"):
            try:
                ply = int(key.split("_")[-1])
            except Exception:
                return
            self.replay_playing = False
            self.set_replay_index(ply)
        elif key == "stay":
            self.do_action({"type": "stay"})
        elif key == "fire":
            if self.scene == "tutorial":
                if self.selected and self.state.can_fire(self.selected):
                    self.do_action({"type": "fire", "from": self.selected})
            elif self.selected and self.state.can_fire(self.selected):
                self.do_action({"type": "fire", "from": self.selected})
        elif key == "takeoff":
            if self.scene == "tutorial":
                if self.selected and self.state.can_takeoff(self.selected):
                    self.do_action({"type": "takeoff", "from": self.selected})
            elif self.selected and self.state.can_takeoff(self.selected):
                self.do_action({"type": "takeoff", "from": self.selected})
        elif key == "surrender":
            self.request_match_action("surrender")
        elif key == "req_restart":
            self.request_match_action("restart")
        elif key == "req_draw":
            self.request_match_action("draw")
        elif key == "req_surrender":
            self.request_match_action("surrender")
        elif key == "req_accept":
            self.answer_request(True)
        elif key == "req_decline":
            self.answer_request(False)
        elif key == "setup_done":
            self.do_action({"type": "setup_done"})
        elif key == "random_setup":
            self.random_setup()
        elif key == "restart":
            self.restart_game()
        elif key == "tut_prev":
            self.tutorial_prev()
        elif key == "tut_next":
            self.tutorial_next()
        elif key == "tut_restart":
            self.tutorial_restart_step()
        elif key == "tut_back":
            self.tutorial_back_to_menu()
        elif key.startswith("quiz_"):
            try:
                idx = int(key.split("_")[1])
            except Exception:
                return
            self.tutorial_answer(idx)
        elif key == "net_guide":
            self.open_net_guide(True)

    def random_setup(self):
        st = self.state
        side = self.setup_side_now()
        if side is None or not self.can_control(side):
            return
        if self.mode == "client":
            for p in st.pieces:
                if p["side"] == side and p["node"]:
                    self.net.send({"type": "action", "action": {"type": "unplace", "node": p["node"]}})
            for k, n in ai_mod.random_setup(side):
                self.net.send({"type": "action", "action": {"type": "place", "kind": k, "node": n}})
            self.awaiting = True
            return
        for p in list(st.pieces):
            if p["side"] == side and p["node"]:
                st.apply({"type": "unplace", "node": p["node"]})
        for k, n in ai_mod.random_setup(side):
            st.apply({"type": "place", "kind": k, "node": n})
        self.message = "已随机布阵，可继续调整或点击完成布阵"

    # ---- 命中检测 ----
    def hit_node(self, pos):
        px, py = pos
        # 炮台点优先
        for c in CANNONS:
            cx = (X(c["cols"][0]) + X(c["cols"][1])) // 2
            cy = (Y(c["rows"][0]) + Y(c["rows"][1])) // 2
            if (px - cx) ** 2 + (py - cy) ** 2 <= 28 ** 2:
                return c["id"]
        # 交叉点
        best, bd = None, 26 ** 2
        for c in COLS:
            for r in ROWS:
                cx, cy = X(c), Y(r)
                d = (px - cx) ** 2 + (py - cy) ** 2
                if d <= bd:
                    bd = d
                    best = f"{c}{r}"
        return best

    # ================= 更新（网络 / AI） =================
    def update(self):
        if self.scene == "replay":
            self.update_replay()
            return
        if self.scene != "game":
            return
        if self.net:
            try:
                while True:
                    msg = self.net.inbox.get_nowait()
                    self.on_net_message(msg)
            except Exception:
                pass
        # 单机 AI
        if self.mode == "single" and self.state is not None and self.state.phase == "play" \
                and self.state.turn == "black" and self.state.winner is None \
                and time.time() >= self.ai_next_time:
            act = ai_mod.choose_action(self.state, self.ai_level)
            ok, msg = self.state.apply(act)
            if not ok:
                ok, msg = self.state.apply({"type": "stay"})
            self.message = msg if ok else act.get("type", "")
            self.selected = None
            self.dests = {}
            self.ai_thinking = False
            self.ai_next_time = time.time() + 0.5
            self.on_state_changed()

    def on_net_message(self, msg):
        t = msg.get("type")
        if t == "_connected":
            if self.mode == "host":
                self.net_status = f"已连接对手：{msg.get('addr', '')}，开始对局"
                self.broadcast_state()
        elif t == "_error":
            self.net_status = msg.get("msg", "网络错误")
        elif t == "_disconnected":
            if self.mode in ("host", "client"):
                self.net_status = "对方已断开连接"
                self.pending_request = None
                self.awaiting = False
        elif t == "state" and self.mode == "client":
            prev_state = self.state
            prev_phase = prev_state.phase if prev_state is not None else None
            new_state = GameState.from_dict(msg["state"])
            new_round = (prev_state is None or prev_phase == "over"
                         or (new_state.phase == "setup_white" and prev_phase not in (None, "setup_white"))
                         or new_state.action_seq < self.last_seen_seq)
            self.state = new_state
            self.awaiting = False
            self.selected = None
            self.dests = {}
            self.net_status = "已同步"
            # 新开局 / 首次同步只对齐序号；正常逐手同步时播放新动作动效
            if new_round:
                self.pending_request = None
                self.last_seen_seq = new_state.action_seq
                self.effects = []
                if prev_state is not None and new_state.phase == "setup_white":
                    self.message = "主机已重新开局，请白方先布阵"
            elif new_state.action_seq > self.last_seen_seq:
                self.on_state_changed()
            if new_state.phase == "over":
                self.pending_request = None
                self.maybe_autosave_record()
            elif new_state.phase == "setup_black" and not self.message:
                self.message = "主机已布阵完成，请黑方布阵"
        elif t == "action" and self.mode == "host":
            act = msg.get("action", {})
            ok, m = self.state.apply(act)
            self.message = m if ok else self.message
            self.broadcast_state()
            if ok:
                self.on_state_changed()
            if ok and self.state.phase == "play" and self.state.turn == "white":
                pass
        elif t == "rematch" and self.mode == "host":
            self.reset_round_state("对方请求再来一局：已重新开局，请白方先布阵")
            self.net_status = "已重新开局，等待对方布阵…"
            self.broadcast_state()
        elif t == "request" and self.mode in ("host", "client"):
            kind = msg.get("kind")
            if kind not in REQUEST_CN:
                return
            from_side = msg.get("from") or ("black" if self.mode == "host" else "white")
            if self.pending_request is not None:
                if self.mode == "host" and self.net and self.net.connected:
                    self.net.send({"type": "request_result", "kind": kind,
                                   "accepted": False, "from": from_side})
                return
            self.pending_request = {"kind": kind, "from": from_side, "outgoing": False}
            self.awaiting = False
            self.selected = None
            self.dests = {}
            other = self._other_side(from_side)
            self.message = f"{SIDE_CN[from_side]}请求{REQUEST_CN[kind]}，请{SIDE_CN[other]}点击同意或拒绝"
        elif t == "request_response" and self.mode == "host":
            pr = self.pending_request
            if pr and pr.get("outgoing") and msg.get("kind") == pr["kind"]:
                self.pending_request = None
                self.host_resolve_request(pr["kind"], pr["from"], bool(msg.get("accepted")))
        elif t == "request_result" and self.mode == "client":
            kind = msg.get("kind")
            accepted = bool(msg.get("accepted"))
            from_side = msg.get("from") or ((self.pending_request or {}).get("from")) or "black"
            self.pending_request = None
            self.awaiting = False
            if kind in REQUEST_CN:
                other = self._other_side(from_side)
                if accepted:
                    if kind == "restart":
                        self.message = f"{SIDE_CN[other]}同意重开：正在重新开局…"
                    elif kind == "surrender":
                        self.message = f"{SIDE_CN[other]}同意认输：{SIDE_CN[from_side]}认输，{SIDE_CN[other]}获胜"
                    else:
                        self.message = f"{SIDE_CN[other]}同意和棋：平局"
                else:
                    self.message = f"{SIDE_CN[other]}拒绝了{REQUEST_CN[kind]}请求，对局继续。"

    # ================= 绘制：游戏界面 =================
    def draw(self):
        if self.scene == "menu":
            self.draw_menu()
        elif self.scene == "difficulty":
            self.draw_difficulty()
        elif self.scene == "netguide":
            self.draw_net_guide()
        elif self.scene == "tutorial_select":
            self.draw_tutorial_select()
        elif self.scene == "tutorial":
            self.draw_tutorial()
        elif self.scene == "records":
            self.draw_record_select()
        elif self.scene == "replay":
            self.draw_replay()
        else:
            self.draw_game()
        if self.show_shortcuts:
            self.draw_shortcuts()

    def draw_game(self):
        self.screen.fill(C_BG)
        self.buttons = []
        self.tray_rects = []
        if self.state is None:
            self.text("正在等待主机数据…", self.f_h1, C_TEXT, SW // 2, SH // 2 - 20, center=True)
            return
        st = self.state
        self.draw_board()
        self.draw_sidebar()

    def draw_board(self):
        st = self.state
        s = self.screen

        # 棋盘卡片底板
        self.card(pygame.Rect(16, 18, 672, 800), fill=C_CARD, border=C_LINE,
                  radius=22, shadow=True, width=1)
        # 棋网区域淡底，突出线路
        pygame.draw.rect(s, (252, 251, 248), pygame.Rect(36, 38, 640, 704), border_radius=16)

        # 界河：淡蓝细带
        rx = (X("e") + X("f")) // 2
        top, bot = Y(11) - 26, Y(1) + 26
        band = pygame.Rect(rx - 12, top, 24, bot - top)
        pygame.draw.rect(s, (223, 237, 242), band, border_radius=12)
        pygame.draw.rect(s, (178, 208, 218), band, width=1, border_radius=12)
        for i, ch in enumerate("界河"):
            self.text(ch, self.f_small, (96, 136, 146), rx, top + 20 + i * 24, center=True)

        # 线路：高铁/铁路粗线，高速/公路细线
        width_map = {"HSR": 7, "RAIL": 7, "HWY": 2, "ROAD": 2}
        color_map = {"HSR": (190, 74, 60), "RAIL": (50, 52, 58),
                     "HWY": (210, 118, 104), "ROAD": (76, 78, 84)}
        for r in ROWS:
            t = ROW_TYPE[r]
            pygame.draw.line(s, color_map[t], (X("a"), Y(r)), (X("j"), Y(r)), width_map[t])
        for c in COLS:
            t = COL_TYPE[c]
            pygame.draw.line(s, color_map[t], (X(c), Y(11)), (X(c), Y(1)), width_map[t])

        # 交叉点：浅色底点 + 细墨点，让路口干净清晰
        for c in COLS:
            for r in ROWS:
                cx, cy = X(c), Y(r)
                pygame.draw.circle(s, (252, 251, 248), (cx, cy), 3)
                pygame.draw.circle(s, (110, 108, 102), (cx, cy), 1)

        # 死区高亮（选中炮台棋子时）
        if st.phase == "play" and self.selected in CANNON_BY_ID:
            cid = self.selected
            for n in death_zone(cid):
                cx, cy = node_xy(n)
                pygame.draw.circle(s, (214, 142, 130), (cx, cy), 27, 2)

        # 设施标签（简约圆角小牌）
        for n, (ft, owner) in FACILITY.items():
            cx, cy = node_xy(n)
            if ft == "hq":
                fill, line, label, w, h = (250, 241, 220), (176, 138, 62), "★ 大本营", 76, 22
            elif ft == "camp":
                fill, line, label, w, h = (228, 241, 232), (92, 150, 108), "营", 30, 22
            else:
                fill, line, label, w, h = (228, 238, 246), (96, 136, 168), "机场", 40, 22
            r = pygame.Rect(cx - w // 2, cy - h // 2, w, h)
            pygame.draw.rect(s, fill, r, border_radius=h // 2)
            pygame.draw.rect(s, line, r, width=1, border_radius=h // 2)
            img = self.f_tiny.render(label, True, line)
            s.blit(img, img.get_rect(center=r.center))

        # 炮台山：淡陶土色圆角方框 + 中心炮位
        for c in CANNONS:
            l, rr = c["cols"]
            d, u = c["rows"]
            x1, x2 = X(l), X(rr)
            y2, y1 = Y(d), Y(u)
            box = pygame.Rect(x1, y1, x2 - x1, y2 - y1).inflate(-10, -10)
            pygame.draw.rect(s, (250, 243, 240), box, border_radius=10)
            pygame.draw.rect(s, (208, 170, 162), box, width=1, border_radius=10)
            cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
            for sx in (-1, 1):
                for sy in (-1, 1):
                    pygame.draw.line(s, (218, 186, 178), (cx + sx * 21, cy + sy * 21), (cx, cy), 1)
            pygame.draw.circle(s, C_TERRA, (cx, cy), 7)
            pygame.draw.circle(s, (255, 255, 253), (cx, cy), 2)
            # 剩余炮弹数小胶囊
            left = self.state.shots.get(c["id"], 0)
            pr = pygame.Rect(cx + 9, cy + 7, 36, 20)
            pygame.draw.rect(s, (252, 245, 242), pr, border_radius=10)
            img = self.f_tiny.render(f"炮{left}", True, (158, 84, 66))
            s.blit(img, img.get_rect(center=pr.center))

        # 行列标记：淡墨色小字
        lab_col = (134, 130, 122)
        for c in COLS:
            self.text(c, self.f_label, lab_col, X(c), Y(1) + 22, center=True)
            self.text(c, self.f_label, lab_col, X(c), Y(11) - 38, center=True)
        for r in ROWS:
            img = self.f_label.render(str(r), True, lab_col)
            s.blit(img, img.get_rect(midright=(BX0 - 26, Y(r))))
            s.blit(img, img.get_rect(midleft=(X("j") + 26, Y(r))))

        # 布阵阶段：可摆放格提示
        if st.phase in ("setup_white", "setup_black"):
            side = self.setup_side_now()
            if self.can_control(side):
                for n in setup_allowed(side):
                    if st.piece_at(n) is None:
                        cx, cy = node_xy(n)
                        pygame.draw.circle(s, (140, 176, 152), (cx, cy), 3)
                mx, my = self.mouse_pos
                hn = self.hit_node((mx, my))
                if hn and hn in setup_allowed(side) and st.piece_at(hn) is None:
                    cx, cy = node_xy(hn)
                    pygame.draw.circle(s, C_ACCENT_SOFT, (cx, cy), 12)
                    pygame.draw.circle(s, C_ACCENT, (cx, cy), 12, 2)

        # 棋盘底层提示：最后一步标记、选中棋子的合法落点、飞机状态
        self.draw_board_hints()

        # 棋子：白子暖白墨边，黑子墨色浅纹
        for p in st.pieces:
            node = p["node"]
            if not node or p.get("dead"):
                continue
            cx, cy = node_xy(node)
            pygame.draw.circle(s, (228, 224, 216), (cx + 1, cy + 2), 23)
            if p["side"] == "white":
                fill, line, txt = (255, 255, 252), (58, 60, 66), (30, 32, 38)
                pygame.draw.circle(s, fill, (cx, cy), 23)
                pygame.draw.circle(s, line, (cx, cy), 23, 2)
            else:
                fill, line, txt = (48, 50, 56), (48, 50, 56), (250, 249, 244)
                pygame.draw.circle(s, fill, (cx, cy), 23)
                pygame.draw.circle(s, (102, 104, 112), (cx, cy), 19, 1)
            if p["kind"] == "FLAG":
                pygame.draw.circle(s, (204, 164, 72), (cx, cy), 18, 2)
            g = self.f_piece.render(PIECE_GLYPH[p["kind"]], True, txt)
            s.blit(g, g.get_rect(center=(cx, cy)))
            # 安全区停留计数角标：已停留/5
            fac = FACILITY.get(node)
            if fac is not None and fac[0] in ("hq", "camp") and st.is_safe_zone(node, p["side"]):
                used = st.safe_turns_of(p)
                if self.scene == "tutorial" and used == 0:
                    pass                        # 教学里 0/5 不显示，避免占满棋盘；进入过再显示
                else:
                    full = used >= SAFE_MAX_TURNS
                    br = pygame.Rect(cx + 8, cy - 29, 28, 18)
                    pygame.draw.rect(s, (252, 236, 232) if full else C_ACCENT_SOFT,
                                     br, border_radius=9)
                    pygame.draw.rect(s, (196, 112, 94) if full else C_ACCENT_LINE,
                                     br, width=1, border_radius=9)
                    bi = self.f_tiny.render(f"{used}/{SAFE_MAX_TURNS}", True,
                                            C_TERRA if full else C_ACCENT)
                    s.blit(bi, bi.get_rect(center=br.center))

        # 选中圈：琥珀色细环
        if self.selected is not None and self.selected in self.gamestate_nodes_ok(st):
            cx, cy = node_xy(self.selected)
            pygame.draw.circle(s, (224, 164, 62), (cx, cy), 28, 3)

        # v1.4.1 键盘光标：墨绿双环，与金色选中圈区分
        if self.kb_cursor in self.gamestate_nodes_ok(st) and self.scene in ("game", "tutorial"):
            cx, cy = node_xy(self.kb_cursor)
            pulse = (math.sin(time.time() * 4.6) + 1.0) / 2.0
            radius = int(31 + 2 * pulse)
            pygame.draw.circle(s, C_ACCENT, (cx, cy), radius, 2)
            pygame.draw.circle(s, C_ACCENT_LINE, (cx, cy), radius - 4, 1)

        # 吃子 / 开炮 / 飞机起降动效（覆盖在棋子上层的短暂提示）
        self.draw_effects()

        # 底部提示
        if self.scene == "tutorial":
            if self.tut_finished:
                tip = "教学完成：可再学一遍、回上一步或回主菜单；N 下一步 · P 上一步 · Esc 重选教程"
            else:
                tut_step = self.tutorial_step()
                goal = tutorial_mod.goal_text(tut_step, self.tut_stage)
                if goal:
                    tip = "教学操作：" + goal + "\n方向键移光标 · Enter 选中/落子 · Tab 切棋子/落点 · N 下一步 · F1 全部快捷键"
                else:
                    tip = "教学提示：读完右侧「规则精讲」后，按 1–4 或 A–D 选择正确答案。\nN 下一步 · P 上一步 · R 重做本步 · F1 查看全部快捷键"
        elif self.scene == "replay":
            tip = "棋谱回放：空格播放/暂停 · ←/→ 单步 · Home/End 开局/终局 · E 导出 · Esc 返回。\n回放模式只读棋谱，不会改动原对局；可点击右侧走法列表跳到任意一步。"
        elif st.phase in ("setup_white", "setup_black"):
            tip = "布阵：方向键移光标 · Tab/1–9 选兵种 · Enter 放置/拿起 · Del 撤下。\nR 随机布阵 · F 完成布阵 · Esc 返回主菜单 · F1 查看全部快捷键。"
        else:
            tip = "左键选子 → 点圈落子（绿=移动 · 红=吃子 · 橙=同归于尽 · 紫=拔旗 · 蓝=上下炮台）\n键盘：方向键光标 · Tab 棋子/落点 · Enter 选中/落子 · S 待命 · F 开炮 · F1 全部快捷键"
        self.draw_wrapped(tip, self.f_small, C_SUB, 44, 748, 616, 23)

        # 结束横幅（复盘模式不遮挡棋盘，结果已显示在右侧）
        if st.phase == "over" and self.scene != "replay":
            banner = pygame.Rect(102, 330, 500, 140)
            self.card(banner, fill=C_CARD, border=C_LINE, radius=20, shadow=True)
            pygame.draw.rect(s, C_ACCENT, (banner.centerx - 18, banner.y + 16, 36, 4), border_radius=2)
            w = st.winner
            last_log = st.log[-1] if st.log else ""
            if w == "draw":
                msg = "双方同意和棋 · 平局" if "同意和棋" in last_log else "双方同归于尽 · 平局"
            else:
                msg = f"{SIDE_CN[w]}获胜！" + ("（对方认输）" if "认输" in last_log else "")
            self.text(msg, self.f_big, C_TERRA if w != "draw" else C_ACCENT,
                      banner.centerx, banner.y + 32, center=True)
            if self.scene == "tutorial":
                if self.tut_finished:
                    sub = "恭喜完成教学！右侧可再学一遍、看回上一步或返回主菜单"
                else:
                    if w == "draw":
                        sub = "本步已结束！点击右侧「下一步」完成教学"
                    else:
                        sub = "拔旗成功！点击右侧「下一步」完成教学"
            elif self.scene == "replay":
                sub = "棋谱终局：可点上一步回看，或导出棋谱留存"
            else:
                sub = "点击右侧“再来一局”“复盘本局”或“返回菜单”"
            self.text(sub, self.f_small, C_SUB,
                      banner.centerx, banner.y + 90, center=True)

    def gamestate_nodes_ok(self, st):
        nodes = set(GRID_INDEX.keys()) | set(CANNON_BY_ID.keys())
        return nodes

    # ================= 最后一步 / 合法落点 / 动作动效 =================
    def on_state_changed(self):
        """状态发生变化时，根据递增的 action_seq 触发一次动画提示。"""
        st = self.state
        if st is None:
            self.effects = []
            self.last_seen_seq = 0
            return
        self.maybe_autosave_record()
        seq = st.action_seq
        if seq < self.last_seen_seq:
            self.last_seen_seq = seq
            self.effects = []
            return
        if seq > self.last_seen_seq:
            act = st.last_action
            if act and act.get("seq") == seq:
                self.spawn_effect(act)
            self.last_seen_seq = seq

    def spawn_effect(self, act):
        now = time.time()
        typ = act.get("type")
        res = act.get("result")
        kind, dur = None, None
        if typ == "move" and res in ("capture", "suicide", "flag"):
            kind, dur = "capture", 0.95
        elif typ == "fire":
            kind, dur = "fire", 1.05
        elif typ == "takeoff":
            kind, dur = "takeoff", 0.95
        elif typ == "land":
            kind, dur = "land", 1.05
        if kind:
            self.effects.append({"kind": kind, "start": now, "duration": dur, "action": act})

    @staticmethod
    def _ease_out(p):
        p = max(0.0, min(1.0, p))
        return 1.0 - (1.0 - p) ** 3

    def _paint_dotted_ring(self, layer, center, radius, color, alpha=220, dot=2):
        cx, cy = center
        for k in range(12):
            ang = 2 * math.pi * k / 12 + math.pi / 12
            px = int(cx + math.cos(ang) * radius)
            py = int(cy + math.sin(ang) * radius)
            pygame.draw.circle(layer, (*color, alpha), (px, py), dot)

    def _paint_small_badge(self, layer, cx, cy, text, color, alpha=245):
        img = self.f_tiny.render(text, True, (255, 255, 253))
        img.set_alpha(alpha)
        rad = 11
        bx, by = int(cx + 24), int(cy - 24)
        if bx + rad > 654:
            bx = int(cx - 24)
        if by - rad < 42:
            by = int(cy + 24)
        pygame.draw.circle(layer, (*color, alpha), (bx, by), rad)
        pygame.draw.circle(layer, (255, 255, 253, min(alpha, 220)), (bx, by), rad, 1)
        layer.blit(img, img.get_rect(center=(bx, by)))

    def _paint_last_tag(self, layer, cx, cy, text):
        img = self.f_tiny.render(text, True, (255, 255, 253))
        w, h = img.get_width() + 14, 20
        rx = int(cx + 18)
        if rx + w > 654:
            rx = int(cx - 18 - w)
        ry = cy - 44
        if ry < 42:
            # 顶行贴近边缘时，放到棋子右侧，避免盖住棋子
            ry = int(cy - 10)
            rx = int(cx + 26) if cx + 26 + w <= 654 else int(cx - 26 - w)
        rect = pygame.Rect(rx, ry, w, h)
        pygame.draw.rect(layer, (*C_LAST_TAG, 232), rect, border_radius=10)
        layer.blit(img, img.get_rect(center=rect.center))

    def _paint_fx_text(self, layer, text, x, y, color, alpha, font):
        alpha = int(max(0, min(255, alpha)))
        img = font.render(text, True, color)
        img.set_alpha(alpha)
        w, h = img.get_width() + 28, img.get_height() + 10
        rx = int(max(44, min(650 - w, x - w / 2)))
        ry = int(max(42, min(735 - h, y - h / 2)))
        pill = pygame.Rect(rx, ry, w, h)
        pygame.draw.rect(layer, (255, 253, 246, min(235, int(alpha * 0.95))), pill, border_radius=h // 2)
        pygame.draw.rect(layer, (*color, alpha), pill, width=2, border_radius=h // 2)
        layer.blit(img, img.get_rect(center=pill.center))

    def _draw_plane(self, layer, cx, cy, angle_deg, color, alpha, scale=1.0):
        # 简约纸飞机 / 战机轮廓，机头朝右（0°），按 angle_deg 旋转
        base = [(16, 0), (4, 3), (-4, 3), (-10, 12), (-14, 12), (-11, 3),
                (-18, 0), (-11, -3), (-14, -12), (-10, -12), (-4, -3), (4, -3)]
        ang = math.radians(angle_deg)
        ca, sa = math.cos(ang), math.sin(ang)
        pts = []
        for x, y in base:
            x *= scale
            y *= scale
            pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
        pygame.draw.polygon(layer, (*color, alpha), pts)
        pygame.draw.circle(layer, (255, 255, 253, min(255, alpha)),
                           (int(cx), int(cy)), max(1, int(2.3 * scale)))

    def _paint_last_move(self, layer, act, show_tag=True):
        typ = act.get("type")
        color = C_LAST
        tag = {"takeoff": "起飞", "land": "降落", "fire": "开炮"}.get(typ, "上一步")
        if typ == "move":
            src, dst = act.get("from"), act.get("to")
            if src:
                sx, sy = node_xy(src)
                pygame.draw.circle(layer, (*color, 24), (sx, sy), 22)
                self._paint_dotted_ring(layer, (sx, sy), 26, color, alpha=155, dot=2)
            if dst:
                dx, dy = node_xy(dst)
                pygame.draw.circle(layer, (*color, 34), (dx, dy), 27)
                self._paint_dotted_ring(layer, (dx, dy), 31, color, alpha=238, dot=3)
                if show_tag:
                    self._paint_last_tag(layer, dx, dy, tag)
        elif typ == "takeoff" and act.get("from"):
            sx, sy = node_xy(act["from"])
            pygame.draw.circle(layer, (*color, 30), (sx, sy), 25)
            self._paint_dotted_ring(layer, (sx, sy), 30, color, alpha=235, dot=3)
            if show_tag:
                self._paint_last_tag(layer, sx, sy, tag)
        elif typ == "land" and act.get("to"):
            dx, dy = node_xy(act["to"])
            pygame.draw.circle(layer, (*color, 34), (dx, dy), 27)
            self._paint_dotted_ring(layer, (dx, dy), 31, color, alpha=238, dot=3)
            if show_tag:
                self._paint_last_tag(layer, dx, dy, tag)
        elif typ == "fire" and act.get("from"):
            cx, cy = node_xy(act["from"])
            pygame.draw.circle(layer, (*color, 30), (cx, cy), 27)
            self._paint_dotted_ring(layer, (cx, cy), 33, color, alpha=235, dot=3)
            if show_tag:
                self._paint_last_tag(layer, cx, cy, tag)

    def _paint_legal_hints(self, layer):
        palette = {
            "move": (C_MOVE_HINT, "", 22),
            "capture": (C_CAPTURE_HINT, "吃", 27),
            "suicide": (C_SUICIDE_HINT, "同", 27),
            "flag": (C_FLAG_HINT, "旗", 27),
            "mount": (C_CANNON_HINT, "上", 25),
            "dismount": (C_CANNON_HINT, "下", 25),
        }
        hover_node = self.hit_node(self.mouse_pos)
        for dst, typ in self.dests.items():
            cx, cy = node_xy(dst)
            col, label, radius = palette.get(typ, (C_MOVE_HINT, "", 22))
            if typ == "move":
                pygame.draw.circle(layer, (*col, 42), (cx, cy), radius)
                pygame.draw.circle(layer, (*col, 235), (cx, cy), radius, 3)
                pygame.draw.circle(layer, (*col, 240), (cx, cy), 5)
            else:
                pygame.draw.circle(layer, (*col, 38), (cx, cy), radius)
                pygame.draw.circle(layer, (*col, 245), (cx, cy), radius, 3)
                self._paint_small_badge(layer, cx, cy, label, col)
            if dst == hover_node:
                pygame.draw.circle(layer, (*col, 135), (cx, cy), radius + 4, 2)

    def draw_board_hints(self):
        """棋盘底层提示：最后一步标记、选中棋子的合法落点、飞机状态。"""
        st = self.state
        layer = self.ov_hint
        layer.fill((0, 0, 0, 0))
        painted = False

        if st.phase in ("play", "over") and st.last_action:
            act = st.last_action
            animating = any(e["action"].get("seq") == act.get("seq") for e in self.effects)
            self._paint_last_move(layer, act, show_tag=not animating)
            painted = True

        if st.phase == "play" and self.selected is not None and self.dests:
            self._paint_legal_hints(layer)
            painted = True

        # 飞机在空中：原机场保留天蓝色虚线标记，提示飞机从哪起飞
        if st.phase == "play":
            last_act = st.last_action if st.last_action and st.last_action.get("seq") == st.action_seq else None
            for p in st.pieces:
                if p.get("air") and p.get("air_from") and not p.get("dead"):
                    # 刚起飞的这一手，金色最后一步标记已经标出机场，避免两种标记叠在一起
                    if last_act and last_act.get("type") == "takeoff" and last_act.get("from") == p["air_from"]:
                        painted = True
                        continue
                    ax, ay = node_xy(p["air_from"])
                    pygame.draw.circle(layer, (*C_AIR, 26), (ax, ay), 22)
                    self._paint_dotted_ring(layer, (ax, ay), 27, C_AIR, alpha=230, dot=2)
                    self._paint_small_badge(layer, ax, ay, "飞", C_AIR)
                    painted = True

        # 当前方可降落：任意空机场高亮
        if st.phase == "play" and st.airborne_piece(st.turn) is not None and self.can_control(st.turn) and self.scene != "replay":
            for a in st.legal_landings():
                ax, ay = node_xy(a)
                pygame.draw.circle(layer, (*C_AIR, 48), (ax, ay), 24)
                pygame.draw.circle(layer, (*C_AIR, 242), (ax, ay), 24, 3)
                self._paint_small_badge(layer, ax, ay, "降", C_AIR)
                painted = True

        if self.scene == "tutorial" and self.tutorial_focus_nodes():
            self._paint_tutorial_focus(layer)
            painted = True

        if painted:
            self.screen.blit(layer, (0, 0))

    def _paint_capture_fx(self, layer, e, p):
        act = e["action"]
        dst = act.get("to")
        if not dst:
            return
        cx, cy = node_xy(dst)
        res = act.get("result")
        col = {"capture": C_CAPTURE_HINT, "suicide": C_SUICIDE_HINT,
               "flag": C_FLAG_HINT}.get(res, C_CAPTURE_HINT)
        text = {"capture": "吃子！", "suicide": "同归于尽！", "flag": "拔旗！"}.get(res, "")
        fade = 1.0 - p
        burst = self._ease_out(p)

        # 中心闪光 + 扩散圆环 + 第二层冲击环
        pygame.draw.circle(layer, (*col, int(105 * fade)), (cx, cy), max(2, int(28 * fade + 8)))
        pygame.draw.circle(layer, (*col, int(235 * fade)), (cx, cy),
                           int(24 + 56 * burst), max(1, int(4 * fade + 1)))
        if p > 0.15:
            r2 = int(22 + 74 * (p - 0.15) / 0.85)
            pygame.draw.circle(layer, (*col, int(135 * fade)), (cx, cy), r2, 2)

        # 放射线
        for k in range(12):
            ang = k * math.pi / 6 + 0.18
            r0 = 17 + 24 * burst
            r1 = 24 + 52 * burst
            x0, y0 = cx + math.cos(ang) * r0, cy + math.sin(ang) * r0
            x1, y1 = cx + math.cos(ang) * r1, cy + math.sin(ang) * r1
            pygame.draw.line(layer, (*col, int(215 * fade)),
                             (int(x0), int(y0)), (int(x1), int(y1)), 2)

        if text:
            tx, ty = cx, cy - 45 - 26 * burst
            self._paint_fx_text(layer, text, tx, ty, col, 255 * fade, self.f_h2)

    def _paint_cannon_fx(self, layer, e, p):
        act = e["action"]
        cid = act.get("from")
        if not cid or cid not in CANNON_BY_ID:
            return
        cx, cy = node_xy(cid)
        fade = 1.0 - p
        burst = self._ease_out(min(1.0, p * 1.8))
        zone = death_zone(cid)

        # 死区提示：每格轻柔泛红 + 边界细圈
        for n in zone:
            nx, ny = node_xy(n)
            pygame.draw.circle(layer, (*C_TERRA, int(34 * fade)), (nx, ny), 17)
            pygame.draw.circle(layer, (*C_TERRA, int(92 * fade)), (nx, ny), 17, 2)

        # 炮台到死区的扇面射线
        for n in zone:
            nx, ny = node_xy(n)
            ex = cx + (nx - cx) * burst
            ey = cy + (ny - cy) * burst
            pygame.draw.line(layer, (*C_TERRA, int(145 * fade)),
                             (int(cx), int(cy)), (int(ex), int(ey)), 2)

        # 炮口爆闪与冲击波
        pygame.draw.circle(layer, (255, 226, 170, int(210 * fade)), (cx, cy), max(3, int(25 * fade + 6)))
        pygame.draw.circle(layer, (*C_TERRA, int(240 * fade)), (cx, cy),
                           int(16 + 88 * burst), max(2, int(5 * fade + 1)))
        for k in range(16):
            ang = k * math.pi / 8
            r0 = 18 + 22 * burst
            r1 = 32 + 40 * burst
            x0, y0 = cx + math.cos(ang) * r0, cy + math.sin(ang) * r0
            x1, y1 = cx + math.cos(ang) * r1, cy + math.sin(ang) * r1
            pygame.draw.line(layer, (*C_TERRA, int(190 * fade)),
                             (int(x0), int(y0)), (int(x1), int(y1)), 2)

        # 被击中的棋子位置画红色 × 标记
        if p > 0.20:
            a = int(240 * fade)
            for v in act.get("victims", []):
                vx, vy = node_xy(v.get("node"))
                d = 11
                pygame.draw.line(layer, (*C_CAPTURE_HINT, a), (vx - d, vy - d), (vx + d, vy + d), 3)
                pygame.draw.line(layer, (*C_CAPTURE_HINT, a), (vx - d, vy + d), (vx + d, vy - d), 3)

        hit_text = f"开炮！命中 {len(act.get('victims', []))}" if act.get("victims") else "开炮！"
        self._paint_fx_text(layer, hit_text, cx, cy - 56 - 18 * burst, C_TERRA, 255 * fade, self.f_h2)

    def _paint_takeoff_fx(self, layer, e, p):
        act = e["action"]
        src = act.get("from")
        if not src:
            return
        x0, y0 = node_xy(src)
        fade = 1.0 - p
        t = self._ease_out(p)
        dx, dy = 46.0, -82.0

        pygame.draw.circle(layer, (*C_AIR, int(245 * fade)), (x0, y0),
                           int(24 + 34 * t), max(2, int(4 * fade + 1)))
        pygame.draw.circle(layer, (*C_AIR, int(62 * fade)), (x0, y0), 20)

        # 跑道虚线尾迹
        for k in range(7):
            tk = t * k / 6.0
            px, py = x0 + dx * tk, y0 + dy * tk
            pygame.draw.circle(layer, (*C_AIR, int(155 * fade)), (int(px), int(py)), max(1, int(3 * tk + 1)))

        x, y = x0 + dx * t, y0 + dy * t
        angle = math.degrees(math.atan2(dy, dx))
        self._draw_plane(layer, x, y, angle, C_AIR, int(255 * fade), 1.0 + 0.15 * t)
        self._paint_fx_text(layer, "起飞！", x0, y0 - 58, C_AIR, 255 * fade, self.f_h2)

    def _paint_landing_fx(self, layer, e, p):
        act = e["action"]
        dst = act.get("to")
        if not dst:
            return
        x2, y2 = node_xy(dst)
        src = act.get("from")
        fade = 1.0 - p
        t = self._ease_out(p)

        if src:
            x1, y1 = node_xy(src)
            ctrlx = (x1 + x2) / 2.0
            ctrly = max(32.0, min(y1, y2) - 120.0)

            def bez(tt):
                return ((1 - tt) ** 2 * x1 + 2 * (1 - tt) * tt * ctrlx + tt ** 2 * x2,
                        (1 - tt) ** 2 * y1 + 2 * (1 - tt) * tt * ctrly + tt ** 2 * y2)

            # 完整航线淡淡的虚线
            for k in range(1, 24):
                rx, ry = bez(k / 24.0)
                pygame.draw.circle(layer, (*C_AIR, 52), (int(rx), int(ry)), 2)
            # 已飞过的尾迹
            steps = max(2, int(18 * t))
            for k in range(1, steps + 1):
                rx, ry = bez(t * k / steps)
                pygame.draw.circle(layer, (*C_AIR, int(200 * fade)), (int(rx), int(ry)), 3)
            x, y = bez(t)
            xa, ya = bez(max(0.0, t - 0.02))
            xb, yb = bez(min(1.0, t + 0.02))
            angle = math.degrees(math.atan2(yb - ya, xb - xa))
            self._draw_plane(layer, x, y, angle, C_AIR, int(255 * fade), 1.0)
        else:
            x, y = x2, y2 - 26 * (1 - t)
            self._draw_plane(layer, x, y, -62, C_AIR, int(255 * fade), 1.0)

        if p > 0.55:
            pp = (p - 0.55) / 0.45
            rr = int(24 + 36 * self._ease_out(pp))
            pygame.draw.circle(layer, (*C_AIR, int(235 * (1 - pp))), (x2, y2),
                               rr, max(2, int(4 * (1 - pp) + 1)))

        self._paint_fx_text(layer, "降落！", x2, y2 - 52, C_AIR, 255 * max(0.35, fade), self.f_h2)

    def draw_effects(self):
        if not self.effects:
            return
        layer = self.ov_fx
        layer.fill((0, 0, 0, 0))
        now = time.time()
        alive = []
        for e in self.effects:
            el = now - e["start"]
            if el < 0:
                el = 0.0
            if el >= e["duration"]:
                continue
            alive.append(e)
            p = min(1.0, max(0.0, el / e["duration"]))
            kind = e["kind"]
            if kind == "capture":
                self._paint_capture_fx(layer, e, p)
            elif kind == "fire":
                self._paint_cannon_fx(layer, e, p)
            elif kind == "takeoff":
                self._paint_takeoff_fx(layer, e, p)
            elif kind == "land":
                self._paint_landing_fx(layer, e, p)
        self.effects = alive
        if alive:
            self.screen.blit(layer, (0, 0))

    # ---------- 侧栏 ----------
    def draw_sidebar(self):
        st = self.state
        s = self.screen
        panel = pygame.Rect(SX - 14, 8, SW - SX + 6, SH - 16)
        self.card(panel, fill=C_CARD, border=C_LINE, radius=22, shadow=True)
        x = SX
        y = 22
        mode_cn = {"single": f"单人模式 · 人机对战（难度 {self.ai_level} 级）", "hotseat": "双人模式 · 同机对战",
                   "host": "联机模式 · 主机（白方）", "client": "联机模式 · 客户端（黑方）"}.get(self.mode, "")
        pygame.draw.rect(s, C_ACCENT, (x, y + 5, 3, 18), border_radius=2)
        self.text(mode_cn, self.f_h2, C_TEXT, x + 12, y)
        y += 36
        if self.net_status:
            self.text(self.fit_text(self.net_status, self.f_small, 438), self.f_small, C_TERRA, x, y)
            y += 24

        if st.phase in ("setup_white", "setup_black"):
            y = self.draw_setup_panel(x, y)
        else:
            y = self.draw_play_panel(x, y)

        # 日志区
        log_top = 600
        pygame.draw.line(s, C_LINE, (x, log_top - 10), (SW - 26, log_top - 10), 1)
        self.text("对局记录", self.f_small, C_SUB, x, log_top)
        ly = log_top + 26
        lines = st.log[-10:]
        for i, line in enumerate(lines):
            col = C_TEXT if i == len(lines) - 1 else (126, 122, 114)
            self.text(self.fit_text(line, self.f_small, 438), self.f_small, col, x, ly)
            ly += 22

    def draw_setup_panel(self, x, y):
        st = self.state
        side = self.setup_side_now()
        ctrl = self.can_control(side) and side is not None
        self.text(f"布阵：{SIDE_CN[side]}  已摆 {st.placed_count(side)} / 25",
                  self.f_h2, C_TEXT, x, y)
        y += 38
        if not ctrl:
            self.text("等待对方布阵…" if self.mode in ("client", "host") else "",
                      self.f_body, C_SUB, x, y)
            y += 30
        else:
            self.text("选择兵种（点击后再点棋盘空格）：", self.f_small, C_SUB, x, y)
            y += 26
        rem = st.remaining_kinds(side) if side else {}
        kinds = list(PIECE_COUNT.keys())
        bw, bh = 214, 40
        for i, k in enumerate(kinds):
            col = i % 2
            row = i // 2
            r = pygame.Rect(x + col * (bw + 8), y + row * (bh + 6), bw, bh)
            sel = (k == self.setup_kind)
            enabled = ctrl and rem.get(k, 0) > 0
            bg = C_ACCENT_SOFT if sel else (C_CARD if enabled else (243, 241, 236))
            pygame.draw.rect(self.screen, bg, r, border_radius=10)
            pygame.draw.rect(self.screen, C_ACCENT if sel else C_LINE, r,
                             width=2 if sel else 1, border_radius=10)
            fg = C_ACCENT if sel else (C_TEXT if enabled else C_DISABLED_TXT)
            self.text(PIECE_GLYPH[k], self.f_glyph, fg, r.x + 12, r.y + 8)
            label = f"×{rem.get(k, 0)}" if PIECE_CN[k] == PIECE_GLYPH[k] else f"{PIECE_CN[k]} ×{rem.get(k, 0)}"
            self.text(label, self.f_small, fg, r.x + 44, r.y + 9)
            if ctrl:
                self.tray_rects.append((r, k))
        y += 5 * (bh + 6) + 10
        # 按钮
        can_done = ctrl and st.placed_count(side) == 25
        self.add_button("setup_done", (x, y, 210, 44), "完成布阵" if ctrl else "等待中…",
                        enabled=can_done, color=C_ACCENT)
        self.add_soft_button("random_setup", (x + 226, y, 210, 44), "随机布阵", enabled=ctrl, font=self.f_body)
        y += 56
        if self.mode in ("host", "client"):
            self.add_soft_button("back", (x, y, 210, 38), "返回主菜单",
                                 enabled=True, font=self.f_small, tone="neutral")
            self.add_soft_button("net_guide", (x + 226, y, 210, 38), "安装免费组网工具",
                                 enabled=True, font=self.f_small)
        else:
            self.add_soft_button("back", (x, y, 436, 38), "返回主菜单",
                                 enabled=True, font=self.f_small, tone="neutral")
        y += 48
        # 提示
        self.message = self.message if self.message else "提示：白方先布阵，完成后轮到黑方（全程明牌）。"
        y = self.draw_wrapped(self.message, self.f_small, (156, 88, 68), x, y, 436, 24)
        return y

    def draw_play_panel(self, x, y):
        st = self.state
        ctrl = self.can_control(st.turn)
        side = st.turn
        br = pygame.Rect(x, y, 436, 44)
        pygame.draw.rect(self.screen, C_PANEL, br, border_radius=12)
        pygame.draw.rect(self.screen, C_LINE, br, width=1, border_radius=12)
        # 左侧棋子色圆点：白方金边暖白，黑方墨色
        dcx, dcy = x + 23, y + 22
        if side == "white":
            pygame.draw.circle(self.screen, (255, 255, 252), (dcx, dcy), 8)
            pygame.draw.circle(self.screen, C_GOLD, (dcx, dcy), 8, 2)
        else:
            pygame.draw.circle(self.screen, (48, 50, 56), (dcx, dcy), 8)
            pygame.draw.circle(self.screen, (120, 122, 130), (dcx, dcy), 5, 1)
        who = f"当前回合：{SIDE_CN[side]}" + ("（你）" if self.mode in ("single", "host", "client") and ctrl else "")
        if self.mode == "single" and side == "black" and self.ai_level >= 3:
            who = f"当前回合：黑方（电脑思考中…）"
        if st.phase == "over":
            who = "对局已结束 · 查看结果"
        self.text(who, self.f_h2, C_TEXT, x + 40, y + 7)
        y += 54

        air = st.airborne_piece(side) if st.phase == "play" else None
        if st.phase == "over":
            w = st.winner
            last_log = st.log[-1] if st.log else ""
            if w == "draw":
                msg = "平局（同意和棋）" if "同意和棋" in last_log else "平局（同归于尽）"
            else:
                msg = f"{SIDE_CN[w]}获胜" + ("（认输）" if "认输" in last_log else "")
            self.text(self.fit_text(f"对局结束：{msg}", self.f_h1, 436),
                      self.f_h1, C_TERRA if w != "draw" else C_ACCENT, x, y)
            y += 46
            self.add_button("restart", (x, y, 210, 44), "再来一局", enabled=True, color=C_ACCENT)
            self.add_soft_button("replay", (x + 226, y, 210, 44), "复盘本局",
                                 enabled=bool(st.initial_state), font=self.f_body)
            y += 52
            self.add_soft_button("export_record", (x, y, 210, 44), "导出棋谱",
                                 enabled=True, font=self.f_body, tone="neutral")
            self.add_soft_button("back", (x + 226, y, 210, 44), "返回主菜单",
                                 enabled=True, font=self.f_body, tone="neutral")
            y += 54
            if self.mode in ("host", "client"):
                self.add_soft_button("net_guide", (x, y, 436, 38), "安装免费组网工具",
                                     enabled=True, font=self.f_small)
                return y + 52
            return y + 8

        # 待处理的对局请求（重开 / 求和 / 认输）：未同意或拒绝前冻结棋盘操作
        if self.pending_request is not None:
            pr = self.pending_request
            kind = pr["kind"]
            from_side = pr["from"]
            outgoing = bool(pr.get("outgoing"))
            card_r = pygame.Rect(x, y, 436, 232)
            self.card(card_r, fill=C_PANEL, border=C_ACCENT_LINE, radius=14, shadow=False)
            pygame.draw.rect(self.screen, C_ACCENT, (x + 16, y + 18, 3, 18), border_radius=2)
            if outgoing:
                title = f"已请求{REQUEST_CN[kind]} · 等待同意"
                sub = ("已向对方发送请求，同意后才生效。\n等待响应期间暂不能行动。"
                       if self.mode != "client" else "已向主机发送请求，同意后才生效。\n等待响应期间暂不能行动。")
                detail = {"restart": "同意后：清空棋盘，按当前模式重新布阵。",
                          "surrender": f"同意后：{SIDE_CN[from_side]}判负，对方获胜。",
                          "draw": "同意后：双方立即和棋，平局结束。"}[kind]
                self.text(title, self.f_h2, C_TEXT, x + 30, y + 12)
                cy = self.draw_wrapped(sub, self.f_small, C_SUB, x + 18, y + 54, 400, 23)
                self.draw_wrapped(detail, self.f_small, C_TEXT, x + 18, cy + 4, 400, 23)
                dots = "." * (1 + int(time.time() * 2.5) % 3)
                self.text("等待响应中" + dots, self.f_small, C_ACCENT, x + 18, y + 190)
            else:
                other = self._other_side(from_side)
                title = f"{SIDE_CN[from_side]}请求{REQUEST_CN[kind]}"
                sub = f"请{SIDE_CN[other]}确认：同意才生效，拒绝则继续对局。"
                detail = {"restart": "同意后：清空棋盘，按当前模式重新布阵。",
                          "surrender": f"同意后：{SIDE_CN[from_side]}判负，{SIDE_CN[other]}获胜。",
                          "draw": "同意后：双方立即和棋，平局结束。"}[kind]
                self.text(title, self.f_h2, C_TEXT, x + 30, y + 12)
                cy = self.draw_wrapped(sub, self.f_small, C_SUB, x + 18, y + 54, 400, 23)
                self.draw_wrapped(detail, self.f_small, C_TEXT, x + 18, cy + 4, 400, 23)
                by2 = y + 174
                self.add_button("req_accept", (x + 12, by2, 200, 42), "同意", enabled=True, color=C_ACCENT)
                self.add_soft_button("req_decline", (x + 224, by2, 200, 42), "拒绝",
                                     enabled=True, font=self.f_body, tone="terra")
            return y + 246

        if not ctrl:
            if self.mode == "single" and side == "black":
                dots = "." * (1 + int(time.time() * 2.5) % 3)
                lv_name = ai_mod.LEVEL_NAMES.get(self.ai_level, f"{self.ai_level} 级").split(" · ")[-1]
                tip = f"电脑（{lv_name}）思考中{dots}" if self.ai_level >= 3 else f"电脑行动中{dots}"
                self.text(tip, self.f_h2, C_ACCENT, x, y)
                y += 34
                self.text("请稍候，电脑想好后会自动落子。", self.f_small, C_SUB, x, y)
                y += 26
            else:
                tip = "等待对方行动…"
                if self.mode == "client" and self.awaiting:
                    tip = "已发送，等待主机确认…"
                self.text(tip, self.f_body, C_SUB, x, y)
                y += 30
        elif air is not None:
            self.text(f"【{PIECE_CN[air['kind']]}】正在空中：点击棋盘上高亮的空机场降落", self.f_body,
                      C_ACCENT, x, y)
            y += 30
        elif st.forced_dismount(side) is not None:
            self.text("5 炮已打完：必须选择炮台四角下炮台", self.f_body, C_TERRA, x, y)
            y += 30
        elif st.must_exit_safe_now(side):
            exp = st.must_exit_safe_now(side)[0]
            fac = FACILITY.get(exp["node"])
            zone_cn = "大本营" if fac and fac[0] == "hq" else "营"
            self.text(f"安全区已满5回合：【{PIECE_CN[exp['kind']]}】必须移出{zone_cn}！",
                      self.f_body, C_TERRA, x, y)
            y += 30
        elif st.expired_safe_pieces(side):
            exp = st.expired_safe_pieces(side)[0]
            self.text(f"安全区已满5回合：【{PIECE_CN[exp['kind']]}】出口被堵，请先移开挡路棋子",
                      self.f_small, C_TERRA, x, y)
            y += 28

        # 选中信息
        if self.selected is not None:
            p = st.piece_at(self.selected)
            if p:
                self.text(f"选中：{SIDE_CN[p['side']]} {PIECE_CN[p['kind']]} @ {self.selected}",
                          self.f_body, C_TEXT, x, y)
                if self.selected in CANNON_BY_ID:
                    cid = self.selected
                    self.text(f"炮台剩余炮弹：{st.shots[cid]} / {MAX_SHOTS}；开炮敌我不分，蓝色圈为死区",
                              self.f_small, C_TERRA, x, y + 26)
                    y += 52
                else:
                    y += 30
                    if st.is_safe_zone(self.selected, p["side"]):
                        used = st.safe_turns_of(p)
                        rem = st.safe_remaining(p)
                        fac = FACILITY.get(self.selected)
                        zone_cn = "大本营" if fac and fac[0] == "hq" else "营"
                        if rem > 0:
                            safe_txt = (f"安全区（{zone_cn}）已停留 {used}/{SAFE_MAX_TURNS}，"
                                        f"剩余 {rem} 回合")
                            safe_col = C_ACCENT
                        else:
                            safe_txt = (f"安全区（{zone_cn}）{used}/{SAFE_MAX_TURNS}："
                                        f"必须离开，终身不能再进")
                            safe_col = C_TERRA
                        self.text(self.fit_text(safe_txt, self.f_small, 436),
                                  self.f_small, safe_col, x, y)
                        y += 24
                    if self.dests:
                        hn = self.hit_node(self.mouse_pos)
                        if hn in self.dests:
                            hint = f"落点 {hn}：{self.describe_dest(hn, self.dests[hn])}"
                            hint_col = C_ACCENT
                        else:
                            hint = f"可落点 {len(self.dests)} 个（见棋盘标记）"
                            hint_col = C_SUB
                        self.text(self.fit_text(hint, self.f_small, 436), self.f_small, hint_col, x, y)
                        y += 24
            else:
                self.selected = None
                self.dests = {}
        else:
            y += 6

        # 动作按钮
        by = y + 6
        bw, bh = 210, 46
        on_cannon = self.selected in CANNON_BY_ID
        stay_ok = (ctrl and air is None and st.forced_dismount(side) is None
                   and not st.expired_safe_pieces(side))
        if on_cannon:
            fire_ok = ctrl and st.can_fire(self.selected)
            self.add_button("fire", (x, by, bw, 44), "开炮（占一回合）", enabled=fire_ok, color=C_TERRA)
            self.add_soft_button("stay", (x + 226, by, bw, 44), "待命（跳过）", enabled=stay_ok, font=self.f_body)
            by += 54
            if self.dests:
                self.add_soft_button("back", (x, by, 436, 38), "取消选中（右键亦可）",
                                     enabled=True, font=self.f_small, tone="neutral")
                by += 48
        else:
            self.add_soft_button("stay", (x, by, bw, 44), "待命（跳过回合）", enabled=stay_ok, font=self.f_body)
            if self.selected and st.can_takeoff(self.selected):
                self.add_button("takeoff", (x + 226, by, bw, 44), "在此机场起飞（占一回合）",
                                enabled=True, color=C_ACCENT, font=self.f_small)
            by += 54
            if self.selected and st.can_takeoff(self.selected):
                self.text("起飞后：下一回合必须选择任意空机场降落（也占一回合）", self.f_small, C_SUB, x, by)
                by += 26
            by += 4

        self.text("对局请求（均需对方同意）", self.f_small, C_SUB, x, by)
        by += 24
        req_ok = ctrl and st.phase == "play" and self.pending_request is None and not self.awaiting
        rw = 140
        self.add_soft_button("req_restart", (x, by, rw, 36), "重开", enabled=req_ok,
                             font=self.f_small, tone="neutral")
        self.add_soft_button("req_draw", (x + rw + 8, by, rw, 36), "求和", enabled=req_ok,
                             font=self.f_small, tone="accent")
        self.add_soft_button("req_surrender", (x + 2 * (rw + 8), by, rw, 36), "认输", enabled=req_ok,
                             font=self.f_small, tone="terra")
        by += 46
        if self.mode in ("host", "client"):
            self.add_soft_button("back", (x, by, 210, 38), "返回菜单", enabled=True,
                                 font=self.f_small, tone="neutral")
            self.add_soft_button("net_guide", (x + 226, by, 210, 38), "安装免费组网工具",
                                 enabled=True, font=self.f_small)
        else:
            self.add_soft_button("back", (x, by, 436, 38), "返回菜单", enabled=True,
                                 font=self.f_small, tone="neutral")
        by += 48
        if self.message and not (self.mode == "single" and side == "black"):
            by = self.draw_wrapped(self.message, self.f_small, (156, 88, 68), x, by, 436, 24)
        return by


def main():
    App().run()


if __name__ == "__main__":
    main()