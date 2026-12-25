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
                    setup_allowed, ALL_AIRPORTS)
from engine import GameState
import ai as ai_mod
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

# ===== 简约暖白配色 =====
C_BG = (246, 244, 239)          # 暖纸色背景
C_PANEL = (250, 249, 245)
C_CARD = (255, 255, 253)        # 卡片白
C_TEXT = (34, 36, 42)           # 墨色正文
C_SUB = (124, 121, 114)         # 暖灰次要文字
C_LINE = (226, 222, 214)        # 发丝分割线
C_ACCENT = (45, 92, 88)         # 墨绿主强调色
C_ACCENT_SOFT = (229, 239, 235)
C_ACCENT_LINE = (140, 176, 168)
C_SHADOW = (232, 228, 220)      # 极浅投影
C_TERRA = (184, 86, 64)         # 陶土红（警示/危险）
C_GOLD = (214, 168, 72)
C_DISABLED = (236, 233, 227)
C_DISABLED_TXT = (158, 154, 147)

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

# 电脑“思考”时长（秒）：3~5 级先展示思考状态再行动，等级越高思考越久
AI_THINK_TIME = {1: 0.35, 2: 0.55, 3: 1.3, 4: 2.0, 5: 2.8}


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
        self.ai_thinking = False    # 电脑是否正处于“思考”阶段（3~5 级先思考再落子）
        self.ai_level = 3           # 人机难度 1~5（开局前选择）
        self.awaiting = False
        self.running = True
        self.menu_buttons = []
        self.guide_return = "menu"
        self.guide_note = ""
        # 最后一步标记与吃子 / 开炮 / 飞机动效
        self.effects = []
        self.last_seen_seq = 0
        self.ov_hint = pygame.Surface((SW, SH), pygame.SRCALPHA)
        self.ov_fx = pygame.Surface((SW, SH), pygame.SRCALPHA)

    def _load_fonts(self):
        path = next((p for p in FONT_CANDIDATES if os.path.exists(p)), None)
        bpath = FONT_B if os.path.exists(FONT_B) else path
        def f(size, bold=False):
            if path is None:
                return pygame.font.Font(None, size + 4)
            return pygame.font.Font(bpath if bold else path, size)
        self.f_title = f(46, True)
        self.f_h1 = f(30, True)
        self.f_h2 = f(24, True)
        self.f_body = f(20)
        self.f_small = f(17)
        self.f_tiny = f(14)
        self.f_piece = f(26, True)
        self.f_glyph = f(20, True)
        self.f_big = f(36, True)
        self.f_label = f(15, True)

    def card(self, rect, fill=None, border=None, radius=18, shadow=True, width=1):
        """简约卡片：极浅投影 + 细描边"""
        s = self.screen
        r = pygame.Rect(rect)
        if shadow:
            pygame.draw.rect(s, C_SHADOW, (r.x + 1, r.y + 4, r.w - 2, r.h), border_radius=radius)
            pygame.draw.rect(s, (239, 236, 229), (r.x, r.y + 2, r.w, r.h), border_radius=radius)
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

    def add_button(self, key, rect, label, enabled=True, color=(66, 110, 180),
                   text_color=(255, 255, 255), font=None):
        """简约扁平按钮：悬停略微提亮，禁用为暖灰"""
        rect = pygame.Rect(rect)
        self.buttons.append((rect, key, enabled))
        font = font or self.f_body
        if enabled:
            hover = rect.collidepoint(self.mouse_pos)
            col = tuple(min(255, c + 16) for c in color) if hover else color
            pygame.draw.rect(self.screen, col, rect, border_radius=11)
            txt_col = text_color
        else:
            col = C_DISABLED
            pygame.draw.rect(self.screen, col, rect, border_radius=11)
            txt_col = C_DISABLED_TXT
        img = font.render(label, True, txt_col)
        r = img.get_rect(center=rect.center)
        self.screen.blit(img, r)

    def draw_soft_button(self, rect, label, font=None, enabled=True):
        rect = pygame.Rect(rect)
        font = font or self.f_small
        if not enabled:
            pygame.draw.rect(self.screen, C_DISABLED, rect, border_radius=10)
            txt_col = C_DISABLED_TXT
        else:
            hover = rect.collidepoint(self.mouse_pos)
            bg = (219, 233, 227) if hover else C_ACCENT_SOFT
            edge = C_ACCENT if hover else C_ACCENT_LINE
            pygame.draw.rect(self.screen, bg, rect, border_radius=10)
            pygame.draw.rect(self.screen, edge, rect, width=1, border_radius=10)
            txt_col = C_ACCENT
        img = font.render(label, True, txt_col)
        r = img.get_rect(center=rect.center)
        self.screen.blit(img, r)

    def add_soft_button(self, key, rect, label, enabled=True, font=None):
        """浅底细描边按钮：与暖白/墨绿页面协调，适合次级入口。"""
        rect = pygame.Rect(rect)
        self.buttons.append((rect, key, enabled))
        self.draw_soft_button(rect, label, font=font, enabled=enabled)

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
            ("single", "单人模式（人机对战）", "您执白方先手，电脑执黑方；开始前选择 1~5 级难度"),
            ("hotseat", "双人模式（同一台电脑）", "白方先布阵，黑方后布阵，轮流落子"),
            ("host", "创建联机房间（主机 · 白方）", "同一 WiFi 可直接联机；不同 WiFi 请先安装免费组网工具"),
            ("join", "加入联机房间（客户端 · 黑方）", "输入主机 IP（可带 :50007）；不同 WiFi 请先用免费组网工具"),
        ]

    def draw_menu(self):
        self.screen.fill(C_BG)
        # 顶部极简点缀：一条细短线 + 小标签
        pygame.draw.rect(self.screen, C_ACCENT, (SW // 2 - 18, 68, 36, 4), border_radius=2)
        self.text("RIVERBANK  ·  BOARD GAME", self.f_tiny, C_ACCENT, SW // 2, 82, center=True)
        self.text("河岸风云 · 军旗", self.f_title, C_TEXT, SW // 2, 108, center=True)
        self.text("10 × 11 交叉点棋盘 ｜ 界河两岸：黑方左岸 · 白方右岸 ｜ 白方先手",
                  self.f_body, C_SUB, SW // 2, 172, center=True)
        items = self.menu_items()
        self.menu_buttons = []
        bw, bh, gap = 600, 78, 14
        x0 = (SW - bw) // 2
        y0 = 228
        for i, (key, title, sub) in enumerate(items):
            r = pygame.Rect(x0, y0 + i * (bh + gap), bw, bh)
            hover = r.collidepoint(self.mouse_pos)
            self.card(r, fill=(253, 254, 251) if hover else C_CARD,
                      border=C_ACCENT_LINE if hover else C_LINE, radius=16, shadow=True)
            # 左侧序号
            self.text(f"0{i + 1}", self.f_tiny, C_ACCENT_LINE if not hover else C_ACCENT,
                      x0 + 24, y0 + i * (bh + gap) + 20)
            self.text(title, self.f_h2, C_ACCENT if hover else C_TEXT,
                      x0 + 66, y0 + i * (bh + gap) + 12)
            self.text(sub, self.f_small, C_SUB, x0 + 68, y0 + i * (bh + gap) + 46)
            if hover:
                self.text("→", self.f_h2, C_ACCENT, r.right - 26, r.y + 24, right=True)
            self.menu_buttons.append((r, key))
        qr = pygame.Rect((SW - 220) // 2, y0 + 4 * (bh + gap) + 10, 220, 48)
        hover = qr.collidepoint(self.mouse_pos)
        pygame.draw.rect(self.screen, (250, 241, 238) if hover else C_CARD, qr,
                         border_radius=24)
        pygame.draw.rect(self.screen, C_TERRA if hover else C_LINE, qr, width=1, border_radius=24)
        self.text("退出游戏", self.f_body, C_TERRA if hover else C_SUB,
                  qr.centerx, qr.y + 11, center=True)
        self.menu_buttons.append((qr, "quit"))

        # 联机提示 + 免费组网工具入口（浅底细描边，不抢主菜单视觉）
        notice = pygame.Rect(x0, 664, bw, 64)
        self.card(notice, fill=C_PANEL, border=C_LINE, radius=14, shadow=False)
        pygame.draw.rect(self.screen, C_ACCENT_LINE, (notice.x + 14, notice.y + 13, 3, 38), border_radius=2)
        self.text("只有同一 WiFi 下的两台电脑才能直接联机", self.f_small, C_TEXT, notice.x + 28, notice.y + 9)
        self.text("不同 WiFi 请先安装免费组网工具，再按软件内指引组网", self.f_tiny, C_SUB,
                  notice.x + 28, notice.y + 36)
        guide_rect = pygame.Rect(notice.right - 190, notice.y + 13, 176, 38)
        hover = guide_rect.collidepoint(self.mouse_pos)
        bg = (219, 233, 227) if hover else C_ACCENT_SOFT
        edge = C_ACCENT if hover else C_ACCENT_LINE
        pygame.draw.rect(self.screen, bg, guide_rect, border_radius=10)
        pygame.draw.rect(self.screen, edge, guide_rect, width=1, border_radius=10)
        img = self.f_small.render("安装免费组网工具", True, C_ACCENT)
        self.screen.blit(img, img.get_rect(center=guide_rect.center))
        self.menu_buttons.append((guide_rect, "net_guide"))

        # 规则速览卡片
        tip_rect = pygame.Rect(x0, 738, bw, 98)
        self.card(tip_rect, fill=C_PANEL, border=None, radius=14, shadow=False)
        tip = ("规则速览：高铁无限行进可转弯 · 铁路无限行进不转弯（到点停一回合）· 高速公路 ≤5 格 · 公路 1 格 ｜ "
               "王无战斗力、可被任何棋子吃；兵可吃后和王 ｜ 拔旗或杀王获胜 ｜ 大本营与营为安全闭锁")
        self.draw_wrapped(tip, self.f_small, C_SUB, x0 + 22, 748, bw - 44, 24)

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
        pygame.draw.rect(s, C_ACCENT, (SW // 2 - 18, 24, 36, 4), border_radius=2)
        self.text("ONLINE PLAY  ·  FREE LAN GUIDE", self.f_tiny, C_ACCENT, SW // 2, 36, center=True)
        self.text("不同 WiFi 联机 · 免费组网指引", self.f_h1, C_TEXT, SW // 2, 58, center=True)
        self.text("只有同一 WiFi 下的两台电脑才能直接联机；不同 WiFi 请按下面步骤先安装免费组网工具",
                  self.f_small, C_SUB, SW // 2, 102, center=True)
        pygame.draw.line(s, C_LINE, (68, 136), (SW - 68, 136), 1)

        # 左侧：四步说明
        lx, lw, top = 68, 632, 150
        for i, (num, title, body) in enumerate(NET_GUIDE_STEPS):
            y = top + i * 104
            r = pygame.Rect(lx, y, lw, 96)
            self.card(r, fill=C_CARD, border=C_LINE, radius=16, shadow=True)
            cx, cy = lx + 38, y + 48
            pygame.draw.circle(s, C_ACCENT_SOFT, (cx, cy), 18)
            pygame.draw.circle(s, C_ACCENT_LINE, (cx, cy), 18, 1)
            nimg = self.f_body.render(num, True, C_ACCENT)
            s.blit(nimg, nimg.get_rect(center=(cx, cy)))
            self.text(title, self.f_h2, C_TEXT, lx + 72, y + 10)
            self.draw_wrapped(body, self.f_small, C_SUB, lx + 74, y + 46, lw - 100, 21)

        # 左下：防火墙放行命令
        fy = top + 4 * 104
        fw = pygame.Rect(lx, fy, lw, 168)
        self.card(fw, fill=C_PANEL, border=C_LINE, radius=16, shadow=False)
        self.text("连不上？在主机放行防火墙端口 50007", self.f_label, C_TEXT, lx + 22, fy + 13)
        cp = pygame.Rect(lx + lw - 22 - 118, fy + 10, 118, 30)
        self.draw_soft_button(cp, "复制放行命令", font=self.f_tiny)
        self.menu_buttons.append((cp, "netguide_copy_fw"))
        self.text("以管理员身份打开 PowerShell，粘贴并回车运行一次：",
                  self.f_tiny, C_SUB, lx + 22, fy + 40)
        cmd_box = pygame.Rect(lx + 22, fy + 62, lw - 44, 48)
        pygame.draw.rect(s, (244, 242, 237), cmd_box, border_radius=10)
        pygame.draw.rect(s, C_LINE, cmd_box, width=1, border_radius=10)
        self.text('New-NetFirewallRule -DisplayName "RiverChess 50007"', self.f_tiny, C_TEXT, cmd_box.x + 14, cmd_box.y + 5)
        self.text("-Direction Inbound -Protocol TCP -LocalPort 50007 -Action Allow", self.f_tiny,
                  C_TEXT, cmd_box.x + 14, cmd_box.y + 24)
        note = self.guide_note or "运行后重新创建联机房间，再让客户端输入主机的虚拟 IP。"
        self.text(self.fit_text(note, self.f_tiny, lw - 44), self.f_tiny,
                  C_ACCENT if self.guide_note else C_SUB, lx + 22, fy + 122)

        # 右侧：官方入口与检查清单
        rx, rw, ry, rh = 722, 390, 150, 588
        rc = pygame.Rect(rx, ry, rw, rh)
        self.card(rc, fill=C_CARD, border=C_LINE, radius=18, shadow=True)
        bx, bwid = rx + 28, rw - 56
        self.text("官方入口", self.f_h2, C_TEXT, bx, ry + 20)
        self.draw_wrapped("第三方软件由官方提供，本游戏不捆绑、不代装。请自行下载、同意协议并登录。",
                          self.f_small, C_SUB, bx, ry + 60, bwid, 22)

        pr = pygame.Rect(bx, ry + 122, bwid, 48)
        hover = pr.collidepoint(self.mouse_pos)
        col = tuple(min(255, c + 16) for c in C_ACCENT) if hover else C_ACCENT
        pygame.draw.rect(s, col, pr, border_radius=11)
        img = self.f_body.render("打开官方下载页", True, (255, 255, 255))
        s.blit(img, img.get_rect(center=pr.center))
        self.menu_buttons.append((pr, "netguide_download"))

        sr = pygame.Rect(bx, ry + 184, bwid, 46)
        self.draw_soft_button(sr, "打开官网说明", font=self.f_body)
        self.menu_buttons.append((sr, "netguide_tutorial"))

        chk = pygame.Rect(bx, ry + 250, bwid, 172)
        self.card(chk, fill=C_PANEL, border=C_LINE, radius=12, shadow=False)
        self.text("小白检查清单", self.f_label, C_ACCENT, chk.x + 16, chk.y + 12)
        checks = [
            "• 两台电脑都安装并登录同一个贝锐账号",
            "• 两台电脑都加入了同一网络，各有虚拟 IP",
            "• 客户端填主机虚拟 IP，不是 192.168.x.x",
            "• 主机先创建房间，客户端再加入",
        ]
        cy2 = chk.y + 42
        for line in checks:
            self.text(self.fit_text(line, self.f_tiny, bwid - 36), self.f_tiny, C_TEXT, chk.x + 16, cy2)
            cy2 += 29

        self.draw_wrapped("浏览器会自动打开官方下载页；若未弹出，请点上方按钮。",
                          self.f_tiny, C_SUB, bx, ry + 432, bwid, 20)

        br = pygame.Rect(bx, ry + rh - 60, bwid, 44)
        self.add_button("netguide_back", br,
                        "返回联机房间" if self.guide_return == "game" else "返回主菜单",
                        enabled=True, color=(158, 152, 142))
        # add_button 写入 self.buttons，指引页统一走 menu_buttons 处理
        self.buttons.pop()
        self.menu_buttons.append((br, "netguide_back"))

        self.text("本游戏不内置任何第三方安装包；组网软件由其官方提供，相关协议与费用以官方说明为准。",
                  self.f_tiny, C_SUB, SW // 2, 766, center=True)

    def draw_difficulty(self):
        """人机对战难度选择界面（1~5 级）"""
        self.screen.fill(C_BG)
        pygame.draw.rect(self.screen, C_ACCENT, (SW // 2 - 18, 34, 36, 4), border_radius=2)
        self.text("选择人机难度", self.f_title, C_TEXT, SW // 2, 52, center=True)
        self.text("您执白方先手，电脑执黑方 ｜ 难度越高，电脑算得越深、失误越少",
                  self.f_body, C_SUB, SW // 2, 116, center=True)
        self.menu_buttons = []
        bw, bh, gap = 760, 82, 12
        x0 = (SW - bw) // 2
        y0 = 162
        tier_colors = {
            1: (124, 154, 126), 2: (96, 140, 148), 3: (58, 100, 104),
            4: (178, 130, 76), 5: (178, 82, 66),
        }
        for lv in range(1, 6):
            r = pygame.Rect(x0, y0 + (lv - 1) * (bh + gap), bw, bh)
            hover = r.collidepoint(self.mouse_pos)
            edge = tier_colors[lv]
            self.card(r, fill=(253, 254, 251) if hover else C_CARD,
                      border=edge if hover else C_LINE, radius=16, shadow=True, width=2 if hover else 1)
            # 左侧难度等级圆徽
            rad = 24
            bcx, bcy = r.x + 46, r.centery
            pygame.draw.circle(self.screen, edge, (bcx, bcy), rad)
            num = self.f_h2.render(str(lv), True, (255, 255, 253))
            self.screen.blit(num, num.get_rect(center=(bcx, bcy)))
            self.text(ai_mod.LEVEL_NAMES[lv], self.f_h2, C_TEXT, r.x + 90, r.y + 11)
            self.text(ai_mod.LEVEL_DESC[lv], self.f_small, C_SUB, r.x + 92, r.y + 44)
            if lv == self.ai_level:
                pill = pygame.Rect(r.right - 104, r.centery - 14, 82, 28)
                pygame.draw.rect(self.screen, C_ACCENT_SOFT, pill, border_radius=14)
                self.text("上次选择", self.f_tiny, C_ACCENT, pill.centerx, pill.y + 6, center=True)
            else:
                self.text("›", self.f_h1, C_LINE if not hover else edge, r.right - 22, r.y + 22, right=True)
            self.menu_buttons.append((r, f"level_{lv}"))
        br = pygame.Rect((SW - 240) // 2, y0 + 5 * (bh + gap) + 14, 240, 48)
        hover = br.collidepoint(self.mouse_pos)
        pygame.draw.rect(self.screen, C_CARD if not hover else (250, 241, 238), br, border_radius=24)
        pygame.draw.rect(self.screen, C_LINE, br, width=1, border_radius=24)
        self.text("返回主菜单", self.f_body, C_SUB if not hover else C_TERRA,
                  br.centerx, br.y + 11, center=True)
        self.menu_buttons.append((br, "back_menu"))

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
        self.net_status = ""
        self.effects = []
        self.last_seen_seq = 0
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
        self.effects = []
        self.last_seen_seq = 0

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

    # ================= 事件 =================
    def on_event(self, ev):
        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
            if self.scene == "difficulty":
                self.scene = "menu"
                return
            if self.scene == "netguide":
                self.leave_net_guide()
                return
            if self.scene == "game" and self.state is not None and self.state.phase in ("setup_white", "setup_black"):
                self.back_to_menu()
                return
        if ev.type == pygame.MOUSEBUTTONDOWN:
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
        self.scene = "menu"

    def on_click(self, pos):
        if self.scene in ("menu", "difficulty", "netguide"):
            for r, key in self.menu_buttons:
                if r.collidepoint(pos):
                    self.menu_click(key)
                    break
            return
        # 游戏内按钮
        for rect, key, enabled in self.buttons:
            if enabled and rect.collidepoint(pos):
                self.on_button(key)
                return
        if self.state is None:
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
            if 1 <= lv <= 5:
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
            self.net_status = "已连接主机，同步中…"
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
            d = st.legal_dests(node)
            if p["kind"] in MOVABLE or node in CANNON_BY_ID:
                self.selected = node
                self.dests = d
                if not d:
                    if st.can_fire(node):
                        self.message = "已选中炮台棋子：点击“开炮”或选择下炮台位置"
                    elif node in CANNON_BY_ID:
                        self.message = "已选中炮台棋子：可点击“开炮”或“待命”"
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
            self.back_to_menu()
        elif key == "stay":
            self.do_action({"type": "stay"})
        elif key == "fire":
            if self.selected and self.state.can_fire(self.selected):
                self.do_action({"type": "fire", "from": self.selected})
        elif key == "takeoff":
            if self.selected and self.state.can_takeoff(self.selected):
                self.do_action({"type": "takeoff", "from": self.selected})
        elif key == "surrender":
            self.do_action({"type": "surrender"})
        elif key == "setup_done":
            self.do_action({"type": "setup_done"})
        elif key == "random_setup":
            self.random_setup()
        elif key == "restart":
            self.restart_game()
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
        elif t == "state" and self.mode == "client":
            prev_state = self.state
            prev_phase = prev_state.phase if prev_state is not None else None
            new_state = GameState.from_dict(msg["state"])
            self.state = new_state
            self.awaiting = False
            self.selected = None
            self.dests = {}
            self.net_status = "已同步"
            # 新开局 / 首次同步只对齐序号；正常逐手同步时播放新动作动效
            if prev_state is None or prev_phase == "over" or new_state.action_seq < self.last_seen_seq:
                self.last_seen_seq = new_state.action_seq
                self.effects = []
            elif new_state.action_seq > self.last_seen_seq:
                self.on_state_changed()
            if self.state.phase == "setup_white" and prev_phase == "over":
                self.message = "主机已重新开局，等待白方先布阵"
            elif self.state.phase == "setup_black" and not self.message:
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

    # ================= 绘制：游戏界面 =================
    def draw(self):
        if self.scene == "menu":
            self.draw_menu()
        elif self.scene == "difficulty":
            self.draw_difficulty()
        elif self.scene == "netguide":
            self.draw_net_guide()
        else:
            self.draw_game()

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

        # 选中圈：琥珀色细环
        if self.selected is not None and self.selected in self.gamestate_nodes_ok(st):
            cx, cy = node_xy(self.selected)
            pygame.draw.circle(s, (224, 164, 62), (cx, cy), 28, 3)

        # 吃子 / 开炮 / 飞机起降动效（覆盖在棋子上层的短暂提示）
        self.draw_effects()

        # 底部提示
        if st.phase in ("setup_white", "setup_black"):
            tip = "布阵：先选兵种，再点己方半区空格摆放；点已摆放的己方棋子可收回。不能放大本营 / 营 / 机场。"
        else:
            tip = "左键选子 → 点圈落子（绿=移动 红=吃子 橙=同归于尽 紫=拔旗 蓝=上下炮台）；金圈=上一步；右键取消。"
        self.draw_wrapped(tip, self.f_small, C_SUB, 44, 752, 616, 24)

        # 结束横幅
        if st.phase == "over":
            banner = pygame.Rect(102, 330, 500, 140)
            self.card(banner, fill=C_CARD, border=C_LINE, radius=20, shadow=True)
            pygame.draw.rect(s, C_ACCENT, (banner.centerx - 18, banner.y + 16, 36, 4), border_radius=2)
            w = st.winner
            if w == "draw":
                msg = "双方同归于尽 · 平局"
            else:
                msg = f"{SIDE_CN[w]}获胜！"
            self.text(msg, self.f_big, C_TERRA if w != "draw" else C_ACCENT,
                      banner.centerx, banner.y + 32, center=True)
            self.text("点击右侧“再来一局”或“返回菜单”", self.f_small, C_SUB,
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
        if st.phase == "play" and st.airborne_piece(st.turn) is not None and self.can_control(st.turn):
            for a in st.legal_landings():
                ax, ay = node_xy(a)
                pygame.draw.circle(layer, (*C_AIR, 48), (ax, ay), 24)
                pygame.draw.circle(layer, (*C_AIR, 242), (ax, ay), 24, 3)
                self._paint_small_badge(layer, ax, ay, "降", C_AIR)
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
        pygame.draw.rect(s, C_ACCENT, (x, y + 4, 4, 22), border_radius=2)
        self.text(mode_cn, self.f_h2, C_TEXT, x + 14, y)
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
            bg = C_ACCENT_SOFT if sel else (C_PANEL if enabled else (244, 242, 237))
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
        self.add_button("setup_done", (x, y, 210, 46), "完成布阵" if ctrl else "等待中…",
                        enabled=can_done, color=C_ACCENT)
        self.add_button("random_setup", (x + 226, y, 210, 46), "随机布阵", enabled=ctrl,
                        color=(120, 138, 132))
        y += 58
        if self.mode in ("host", "client"):
            self.add_button("back", (x, y, 210, 40), "返回主菜单", enabled=True, color=(158, 152, 142))
            self.add_soft_button("net_guide", (x + 226, y, 210, 40), "安装免费组网工具",
                                 enabled=True, font=self.f_small)
        else:
            self.add_button("back", (x, y, 436, 40), "返回主菜单", enabled=True, color=(158, 152, 142))
        y += 50
        # 提示
        self.message = self.message if self.message else "提示：白方先布阵，完成后轮到黑方（全程明牌）。"
        y = self.draw_wrapped(self.message, self.f_small, (156, 88, 68), x, y, 436, 24)
        return y

    def draw_play_panel(self, x, y):
        st = self.state
        ctrl = self.can_control(st.turn)
        side = st.turn
        badge_col = (252, 251, 247) if side == "white" else (246, 245, 241)
        badge_txt = C_TEXT
        br = pygame.Rect(x, y, 436, 46)
        pygame.draw.rect(self.screen, badge_col, br, border_radius=12)
        pygame.draw.rect(self.screen, C_LINE, br, width=1, border_radius=12)
        # 左侧棋子色圆点：白方金边暖白，黑方墨色
        dcx, dcy = x + 23, y + 23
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
        self.text(who, self.f_h2, badge_txt, x + 40, y + 8)
        y += 56

        air = st.airborne_piece(side) if st.phase == "play" else None
        if st.phase == "over":
            w = st.winner
            msg = "平局" if w == "draw" else f"{SIDE_CN[w]}获胜"
            self.text(f"对局结束：{msg}", self.f_h1, C_TERRA if w != "draw" else C_ACCENT, x, y)
            y += 46
            if self.mode in ("single", "hotseat"):
                self.add_button("restart", (x, y, 210, 46), "再来一局", enabled=True, color=C_ACCENT)
                self.add_button("back", (x + 226, y, 210, 46), "返回主菜单", enabled=True, color=(158, 152, 142))
                return y + 60
            self.add_button("restart", (x, y, 210, 46), "再来一局", enabled=True, color=C_ACCENT)
            self.add_button("back", (x + 226, y, 210, 46), "返回主菜单", enabled=True, color=(158, 152, 142))
            y += 56
            self.add_soft_button("net_guide", (x, y, 436, 40), "安装免费组网工具",
                                 enabled=True, font=self.f_small)
            return y + 54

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
        stay_ok = ctrl and air is None and st.forced_dismount(side) is None
        if on_cannon:
            fire_ok = ctrl and st.can_fire(self.selected)
            self.add_button("fire", (x, by, bw, bh), "开炮（占一回合）", enabled=fire_ok, color=C_TERRA)
            self.add_button("stay", (x + 226, by, bw, bh), "待命（跳过）", enabled=stay_ok, color=(74, 104, 112))
            by += 56
            if self.dests:
                self.add_button("back", (x, by, 436, 40), "取消选中（右键亦可）", enabled=True, color=(166, 160, 150))
                by += 50
        else:
            self.add_button("stay", (x, by, bw, bh), "待命（跳过回合）", enabled=stay_ok, color=(74, 104, 112))
            if self.selected and st.can_takeoff(self.selected):
                self.add_button("takeoff", (x + 226, by, bw, bh), "在此机场起飞（占一回合）",
                                enabled=True, color=C_ACCENT, font=self.f_small)
            by += 56
            if self.selected and st.can_takeoff(self.selected):
                self.text("起飞后：下一回合必须选择任意空机场降落（也占一回合）", self.f_small, C_SUB, x, by)
                by += 26
            by += 4

        if self.mode in ("host", "client"):
            self.add_button("surrender", (x, by, 118, 36), "认输", enabled=ctrl and st.phase == "play",
                            color=(176, 134, 122), font=self.f_small)
            self.add_button("back", (x + 126, by, 118, 36), "返回菜单", enabled=True,
                            color=(166, 160, 150), font=self.f_small)
            self.add_soft_button("net_guide", (x + 252, by, 184, 36), "安装免费组网工具",
                                 enabled=True, font=self.f_small)
        else:
            self.add_button("surrender", (x, by, 130, 36), "认输", enabled=ctrl and st.phase == "play",
                            color=(176, 134, 122), font=self.f_small)
            self.add_button("back", (x + 146, by, 150, 36), "返回菜单", enabled=True,
                            color=(166, 160, 150), font=self.f_small)
        by += 46
        if self.message and not (self.mode == "single" and side == "black"):
            by = self.draw_wrapped(self.message, self.f_small, (156, 88, 68), x, by, 436, 24)
        return by


def main():
    App().run()


if __name__ == "__main__":
    main()