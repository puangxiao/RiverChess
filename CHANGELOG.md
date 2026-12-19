# 更新日志

本项目的所有重要变更都记录在此文件中。

格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [未发布]

### 变更

- 整理 GitHub 发布配套文件（许可证、Issue / PR 模板、贡献指南、安全策略、CI 与自动发布工作流）。
- `启动游戏.bat` 改为自动查找 Python，不再依赖本机固定路径。
- `安装包脚本/RiverChess.spec` 与 `RiverChess.iss` 改为相对路径，可在任意目录及 GitHub Actions 中构建。

## [1.0.0] - 2026-12-19

首个正式版本。

### 新增

- **规则引擎**（`game/engine.py`、`game/config.py`）
  - 10 × 11 交叉点棋盘，界河位于 e / f 列之间。
  - 四类线路：高速铁路（无限行进、可转弯）、铁路（无限直行、不转弯）、高速公路（最多 5 格）、公路（1 格）。
  - 25 枚棋子 / 方：王 1、后 1、车 2、贵族 2、丞相 3、兵 5、地雷 5、炸弹 5、旗 1。
  - 吃子等级与特例：兵可吃后、兵可吃王；王不能吃任何子。
  - 地雷不可移动、碰即同归于尽；炸弹可沿线移动、撞敌同归于尽、不能拔旗。
  - 炮台山 4 座：上下炮台与开炮各占一回合，每座 5 发，敌我不分，大本营与营免疫。
  - 机场 4 座：起飞占一回合，下一回合飞往任意空机场降落，王不能乘机。
  - 大本营与营安全闭锁；拔旗或杀王立即获胜。
- **电脑 AI**（`game/ai.py`）：1~5 级难度，含布阵方案与走子启发式、4~5 级前瞻计算。
- **联机通信**（`game/net.py`）：局域网 TCP 按行 JSON，主机权威、逐手广播局面快照。
- **图形界面**（`game/ui.py`）：主菜单、难度选择、布阵界面、对弈界面，窗口可自由缩放并等比适配。
- **启动入口**：`main.py`、`河岸风云.py`、`启动游戏.bat`。
- **规则引擎自测**（`game/test_engine.py`）。
- **打包与安装**：PyInstaller 配置、Inno Setup 安装包脚本、Windows 版本信息与图标。
- **文档与发布配套**：README、规则表、规则清单、LICENSE、更新日志、贡献指南、行为准则、安全策略、发布流程、Issue / PR 模板、CI 与 Release 工作流。

### 下载

- `RiverChess_Setup_v1.0.0.exe`：Windows 10 / 11（64 位）安装包，内置运行环境，无需安装 Python。

[未发布]: https://github.com/puangxiao/RiverChess/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/puangxiao/RiverChess/releases/tag/v1.0.0