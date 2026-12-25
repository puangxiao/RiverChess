# 河岸风云 · 军旗（RiverChess）

一款使用 **Python + pygame** 实现的「河岸风云 · 军旗」桌游：10 × 11 交叉点棋盘、四类线路、炮台山、机场、地雷与炸弹，支持 **单人（人机对战）**、**同机双人** 和 **局域网联机** 三种模式。

![Platform](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-2D5C58?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![pygame](https://img.shields.io/badge/pygame-2.5%2B-4A7F3B?style=flat-square)
![Version](https://img.shields.io/badge/version-1.1.0-2D5C58?style=flat-square)
![License](https://img.shields.io/badge/license-Non--Commercial-B85640?style=flat-square)

## 界面预览

| 主菜单 | 难度选择 |
| :---: | :---: |
| ![主菜单](预览图/主菜单.png) | ![难度选择](预览图/难度选择.png) |
| **布阵界面** | **对弈界面** |
| ![布阵界面](预览图/布阵界面.png) | ![对弈界面](预览图/对弈界面.png) |
| **联机界面** | **免费组网指引** |
| ![联机界面](预览图/联机界面.png) | ![组网指引](预览图/组网指引.png) |

## 功能特性

- **三种模式**
  - 单人模式（人机对战）：您执白方先手，电脑执黑方，开局前从 1~5 级难度中任选其一。
  - 双人模式：同一台电脑轮流操作，白方先布阵、黑方后布阵，白方先手。
  - 联机模式：同一 WiFi / 局域网内 TCP 联机，主机执白方、客户端执黑方，主机为权威端逐手广播局面；不同 WiFi 时可使用游戏内“安装免费组网工具”指引，自行安装官方免费组网工具后跨网联机。
- **五档人机难度**：每一级都会前瞻计算对手的应手——1 级看一步反击但判断较粗，2 级看对手最佳一步，3 级算两步，4 级算三步，5 级大师深度算四步；电脑会主动使用飞机奇袭，也会抢占炮台并在合适时机开炮。3~5 级电脑会先显示“电脑思考中…”。
- **完整规则引擎**：高铁 / 铁路 / 高速公路 / 公路四类线路、炮台山（上下炮台占一回合、每座 5 发、敌我不分）、机场起降（王不能乘机）、地雷与炸弹、安全闭锁的大本营与营、拔旗或杀王获胜。
- **清晰的界面**：1180 × 860 逻辑画面，窗口可拖动、可自由拉伸 / 最大化，棋盘与文字自动等比缩放并居中。
- **对弈提示与动作动效**：选中棋子后高亮所有合法落点（吃子 / 同归于尽 / 拔旗 / 上下炮台带文字角标，悬停显示落点说明）；暖金色虚线标出最后一步；吃子、同归于尽、拔旗有冲击环与浮字提示，开炮有炮口爆闪、死区泛红与命中标记，飞机起飞 / 降落有航线虚线和纸飞机动画。联机双方同步播放。
- **开箱即用的发布包**：提供 PyInstaller 打包配置、Inno Setup 安装包脚本，以及 GitHub Actions 的持续集成和自动发布工作流。

## 快速开始

### 方式一：下载安装包（推荐给玩家）

前往 [Releases](https://github.com/puangxiao/RiverChess/releases) 页面，下载最新的 `RiverChess_Setup_v1.1.0.exe`，双击安装即可。

- 系统要求：Windows 10 / 11（64 位）
- 安装包已内置 Python 运行环境，**无需另外安装 Python 或 pygame**

### 方式二：从源码运行

环境要求：Windows + Python 3.10 及以上（已在 Python 3.13 / 3.14 上测试）+ pygame 2.5 及以上。

```bash
git clone https://github.com/puangxiao/RiverChess.git
cd RiverChess
pip install -r requirements.txt
python main.py
```

也可以直接双击 `启动游戏.bat`：它会优先启动已打包的 `RiverChess.exe`（发布包），找不到时再检查本机是否有可用的 Python + pygame，两者都没有时会给出明确提示并停留，不再闪退。安装包安装完成后，建议从桌面或开始菜单的“河岸风云”快捷方式启动。

## 操作说明

- **布阵**：右侧点兵种，再点己方半区空格摆放；点已摆己方棋子回收；可“随机布阵”；摆满 25 枚点“完成布阵”。
- **对弈**：左键点己方棋子显示可落点（绿=普通移动，红=可吃，橙=碰雷/炸同归于尽，紫=拔旗，蓝=上下炮台；吃 / 同 / 旗 / 上 / 下角标与悬停说明会提示落点效果）；点目标格落子；最后一步用暖金色虚线圈和标签标出；吃子 / 开炮 / 飞机起降会播放短暂动画；右键或“取消选中”。
- **炮台**：从四角交叉点可选中炮台点（蓝圈）上去；站上炮台后点“开炮”（占一回合），每座炮台共 5 发；炮弹打完后必须选择四角下炮台。
- **飞机**：棋子停在机场时，选中后点“在此机场起飞”；下一回合点击高亮空机场降落。
- **其他**：“待命”跳过回合；“认输”直接结束；“返回菜单”退出当前对局。

### 单人模式难度

| 难度 | 说明 |
| --- | --- |
| 1 级 · 新手 | 电脑经常随机走子，失误很多（布阵也随机） |
| 2 级 · 初级 | 会吃子、会向你的旗推进，但判断粗糙、漏看威胁 |
| 3 级 · 中级 | 正常棋力，攻防均衡，会抢占炮台与要道 |
| 4 级 · 高级 | 多算一步，会避开对手的吃子与拔旗威胁 |
| 5 级 · 大师 | 深度计算交换得失并预判后续反击，极力保护王与旗 |

3~5 级电脑会先显示“电脑思考中…”并停留片刻再落子（3 级约 1.3 秒、4 级约 2 秒、5 级约 2.8 秒），期间不能替电脑操作。对局侧栏标题会显示当前难度，例如“单人模式 · 人机对战（难度 4 级）”。

### 联机模式

**同一 WiFi 下**：一台电脑选“创建联机房间（主机 · 白方）”，界面显示本机 IP；另一台选“加入联机房间（客户端 · 黑方）”并输入该 IP（默认端口 50007，也可直接粘贴 `IP:50007`）。Windows 防火墙首次弹出时请允许访问。

**不同 WiFi 下**：主页和联机界面都提供“安装免费组网工具”按钮。点击后会打开游戏内《不同 WiFi 联机 · 免费组网指引》，并由默认浏览器打开贝锐蒲公英官方下载页；软件本身**不内置、不代装任何第三方安装包**，由用户自行下载、同意协议并登录。两台电脑登录同一账号加入同一虚拟网络后，客户端输入主机的虚拟 IP（也可点指引页里的“打开官网说明”查看官方教程）。若主机防火墙拦截，可使用指引页的“复制放行命令”在主机管理员 PowerShell 中运行一次。

联机通信为明文 TCP（按行 JSON），不加密、不做身份认证，请仅在可信网络中与熟人游戏使用，不要直接暴露到公网。

## 规则要点

![棋盘标准版](棋盘_标准版.png)

- 棋盘 10×11 交叉点 + 4 个炮台点；界河在 e / f 列之间，只可沿穿越界河的线路通过。
- 线型：高铁（红粗，无限行进可转弯）、铁路（黑粗，无限直行不转弯、到点停一回合）、高速（红细，最多 5 格直行）、公路（黑细，1 格直行）。
- 吃子：高级吃低级、同级互吃、低级不能吃高级；兵可吃后、吃王；王不能吃任何子但可被任何棋子吃。
- 地雷：不可动，碰即与触发者同归于尽，敌我不分。
- 炸弹：可移动，走法与其他棋子一致；停在原地不炸，走到敌方棋子 / 地雷 / 炸弹所在格即同归于尽（含敌方王）；不能拔旗，敌方旗所在格对炸弹视为阻挡；己方棋子挡路。
- 旗：不可动，走到旗所在格即拔旗获胜；王死同样立即判负。
- 大本营（黑 d8 / 白 g8，仅归属方）与营（d4、d2、g4、g2，双方通用）：安全闭锁，同时仅容一人，区内不可被攻击、免疫炮火，不可布置地雷 / 炸弹；区内棋子可对外攻击。
- 炮台：方格中心炮台点，四角登山道上下；上下各占一回合；开炮占一回合；最多 5 发；敌我不分；死区为炮台方格周围 3×3 方格覆盖的交叉点。
- 飞机：机场起飞占一回合，下一回合飞往任意空机场降落占一回合，每架载一人，王不能乘机。

完整规则与实现口径见 [规则表.md](规则表.md)；早期规则清单与补充说明见 [规则清单.md](规则清单.md)。

## 目录结构

```text
河岸风云/
├─ main.py                      启动入口（ASCII 文件名，等价于 河岸风云.py）
├─ 河岸风云.py                  中文名启动入口
├─ 启动游戏.bat                 双击启动（优先打包版；否则校验 Python+pygame，失败给出提示）
├─ requirements.txt             Python 依赖
├─ game/
│  ├─ config.py                 棋盘 / 线路 / 设施 / 棋子配置
│  ├─ engine.py                 规则引擎（走法、吃子、炮台、飞机、布阵、胜负）
│  ├─ ai.py                     电脑布阵与走子启发式（1~5 级）
│  ├─ net.py                    联机通信（TCP 按行 JSON）
│  ├─ ui.py                     pygame 界面
│  └─ test_engine.py            规则引擎自测
├─ 安装包脚本/
│  ├─ RiverChess.spec           PyInstaller 打包配置（路径自适应）
│  ├─ RiverChess.iss            Inno Setup 安装包脚本（相对路径）
│  ├─ ChineseSimplified.isl     Inno Setup 简体中文语言文件（随仓库提供）
│  └─ version_info.txt          Windows 可执行文件版本信息
├─ 打包资源/                    应用图标（app.ico、app_1024.png）
├─ 预览图/                      界面截图（README 使用）
├─ 棋盘_标准版.png              按确认线路重绘的标准棋盘图
├─ 棋盘_清理版.png              手绘棋盘照片清理版
├─ 规则表.md                    最终确认规则表（含实现口径）
├─ 规则清单.md                  规则清单（持续补充）
├─ LICENSE                      许可证（中文正文 + 英文对照）
├─ 许可协议.txt                 安装向导中显示的中文许可协议
├─ CHANGELOG.md                 更新日志
├─ CONTRIBUTING.md              贡献指南
├─ CODE_OF_CONDUCT.md           行为准则
├─ SECURITY.md                  安全策略
├─ RELEASING.md                 版本发布流程
└─ .github/                     Issue 表单、PR 模板、CI 与自动发布工作流
```

## 自测

```bash
python game/test_engine.py
```

全部通过时输出 `ALL ENGINE TESTS PASSED`。用例覆盖布阵限制、四种线路走法、高铁转弯、吃子等级、地雷同归于尽、炮台上下 / 开火 / 免疫区、机场起降、拔旗获胜、移动炸弹等。每次 push 和 Pull Request 都会由 GitHub Actions 在 Windows + Python 3.13 上自动运行该测试（见 `.github/workflows/ci.yml`）。

## 打包成 exe / 安装包

需要在 Windows 上安装 Python 依赖、PyInstaller 以及 [Inno Setup 6](https://jrsoftware.org/isinfo.php)：

```powershell
pip install -r requirements.txt pyinstaller
python -m PyInstaller 安装包脚本/RiverChess.spec --noconfirm --clean --distpath 发布/dist --workpath 发布/build
ISCC 安装包脚本/RiverChess.iss
```

- 可执行目录：`发布/dist/RiverChess/RiverChess.exe`
- 安装包：`发布/RiverChess_Setup_v1.1.0.exe`

`发布/`、`build/`、`dist/` 已在 `.gitignore` 中忽略，构建产物请通过 GitHub Releases 发布，不要提交到仓库。

## 发布版本

推送形如 `v1.1.0` 的标签后，`.github/workflows/release.yml` 会自动运行测试、打包 exe、编译安装包并创建 GitHub Release 上传安装包：

```bash
git tag v1.1.0
git push origin v1.1.0
```

不使用 Git 时，也可以在仓库页面进入 **Actions → Release → Run workflow**，填写标签 `v1.1.0` 后手动运行，效果相同。

首次把仓库推送到 GitHub 的步骤（网页上传或 Git 命令）、版本号修改位置和发布前检查清单见 [RELEASING.md](RELEASING.md)。

## 贡献

欢迎提交 Issue 和 Pull Request！提交前请阅读 [CONTRIBUTING.md](CONTRIBUTING.md) 和 [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)。安全问题请按 [SECURITY.md](SECURITY.md) 私下报告。

## 许可证

本项目采用自定义的**非商业许可**（`LicenseRef-RiverChess-NC-1.0`）：允许个人非商业使用、研究、修改与非商业再分发；**禁止任何商业用途**；再分发修改版必须保留署名与非商业条款。完整条款见 [LICENSE](LICENSE)（中文正文，附英文对照；如中英文有歧义以中文为准），安装向导中显示的版本为 [许可协议.txt](许可协议.txt)。

Copyright © 2026 Pax RiverChess · 河岸风云 · 2026