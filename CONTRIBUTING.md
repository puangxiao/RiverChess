# 贡献指南

感谢你愿意为「河岸风云 · 军旗」做出贡献！无论是反馈问题、补充规则细节，还是改进界面与代码，都非常欢迎。

## 提交 Issue

- 提交前请先搜索已有 Issue，避免重复。
- 反馈问题时请使用仓库的 **Bug 反馈** Issue 表单，尽量写明：版本号、运行方式（安装包 / 源码）、模式（单人 / 双人 / 联机）、复现步骤、期望结果与实际结果，并附上截图或日志。
- 规则相关的问题请对照 [规则表.md](规则表.md)；如果认为规则表本身有歧义，也请一并说明。

## 开发环境

- 操作系统：Windows 10 / 11
- Python：3.10 及以上（推荐 3.13）
- 依赖：`pip install -r requirements.txt`

```bash
git clone https://github.com/puangxiao/RiverChess.git
cd RiverChess
pip install -r requirements.txt
python main.py
```

## 运行测试

提交代码前请先在本地运行规则引擎自测，确保全部通过：

```bash
python game/test_engine.py
```

全部通过时最后一行输出 `ALL ENGINE TESTS PASSED`。Pull Request 也会由 GitHub Actions 自动运行同一测试。

## 代码约定

- **规则与界面分离**：`game/engine.py` 与 `game/config.py` 不依赖 pygame，可独立单测；`game/ui.py` 只负责绘制与交互。
- **规则改动**：先在 `engine.py` 实现，再在 `game/test_engine.py` 中补充对应的用例；涉及规则口径变化时同步更新 `规则表.md`。
- **电脑 AI**：位于 `game/ai.py`，修改后请确认 1~5 级都能正常布阵并完成至少数十步对局。
- **界面**：横纵坐标换算统一使用 `X()` / `Y()` / `node_xy()`，逻辑画面固定为 1180 × 860，实际窗口尺寸由 `present()` 等比缩放。
- 保持现有代码风格（4 空格缩进、UTF-8 编码、中文注释与提示语），不要提交 `__pycache__`、`发布/`、`build/`、`dist/` 等生成物。

## 提交 Pull Request

1. 从 `main` 分支创建新分支，例如 `fix/cannon-rule` 或 `feat/ai-level`。
2. 完成修改并补充 / 更新测试。
3. 在本地运行 `python game/test_engine.py`，并确认游戏界面可以正常启动、走完一局。
4. 按仓库的 PR 模板填写改动说明、改动类型和测试情况。
5. 提交 Pull Request，等待 CI 与维护者审查。

## 许可证

本项目采用**非商业许可**（见 [LICENSE](LICENSE)）。你提交的贡献将同样按本项目许可证发布；请勿在代码、图片或文档中引入版权不兼容或限制商业使用的第三方素材。