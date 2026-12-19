# 发布流程（RELEASING）

本文说明如何把「河岸风云 · 军旗」首次发布到 GitHub，以及之后如何发布新版本。

## 一、首次发布到 GitHub

目标仓库：<https://github.com/puangxiao/RiverChess>

### 1. 在 GitHub 上创建空仓库

1. 登录 GitHub，点击右上角 **+** → **New repository**。
2. Repository name 填 `RiverChess`，选择 Public。
3. **不要**勾选 “Add a README file”“Add .gitignore”“Choose a license”——这些文件本仓库已经准备好，勾选会产生冲突。
4. 点击 **Create repository**。

### 2. 上传项目文件

#### 方式 A：GitHub 网页上传（无需安装 Git）

1. 在仓库首页点击 **uploading an existing file**（上传现有文件）。
2. 打开你本机上的项目文件夹（包含 `main.py`、`README.md` 的那一层），在文件资源管理器的 **查看 → 显示 → 隐藏的项目** 中勾选显示隐藏文件。
3. 在文件夹内按 `Ctrl + A` 全选所有文件和文件夹（确保包括 `.github`、`.gitignore`、`.gitattributes`、`.editorconfig`），把它们一起拖进网页的上传框。**不要**把 `河岸风云` 文件夹本身拖进去，否则所有文件会多套一层目录。
4. 等待全部 42 个文件上传完毕，在下方填写提交说明（例如 `chore: initial release v1.0.0`），点击绿色按钮 **Commit changes**。

#### 方式 B：Git 命令（推荐熟悉命令行者）

本机需要先安装 [Git for Windows](https://gitforwindows.org/)（或使用 GitHub Desktop）。在项目根目录打开终端：

```bash
cd /d 你的项目文件夹

git init -b main
git config user.name "你的名字"
git config user.email "你的 GitHub 邮箱"

# 先用 status 确认哪些文件会被提交：
# 发布/、.tools/、game/__pycache__/ 应被 .gitignore 忽略，不会出现在列表中
git status

git add .
git commit -m "chore: initial release v1.0.0"
git remote add origin https://github.com/puangxiao/RiverChess.git
git push -u origin main
```

推送时如果要求登录，可使用 GitHub 账号密码 / 浏览器授权（Git Credential Manager）或 Personal Access Token。

### 3. 发布第一个 Release

推送 `v1.0.0` 标签后，`.github/workflows/release.yml` 会自动运行测试 → 用 PyInstaller 打包 exe → 用 Inno Setup 生成安装包 → 创建 GitHub Release 并上传 `RiverChess_Setup_v1.0.0.exe`：

```bash
git tag v1.0.0
git push origin v1.0.0
```

#### 网页操作（未安装 Git 时）

1. 打开仓库的 **Actions** 页面，左侧选择 **Release** 工作流。
2. 点击右侧 **Run workflow**，在标签输入框中填写 `v1.0.0`，点击绿色的 **Run workflow**。
3. 等待工作流变绿（通常 2~4 分钟）；完成后到 **Releases** 页面确认已生成 `v1.0.0`，附件中有 `RiverChess_Setup_v1.0.0.exe`。

> 首次使用工作流时，GitHub 可能提示需要启用 Actions：在 **Settings → Actions → General** 中选择 **Allow all actions and reusable workflows** 并保存即可。

> 如果 Actions 不可用或构建失败，也可以手动发布：在本机按下方“本地构建”生成安装包，然后在 GitHub 仓库 **Releases** → **Draft a new release** → 新建标签 `v1.0.0` → 把 `发布/RiverChess_Setup_v1.0.0.exe` 拖入附件区 → **Publish release**。

### 4. 完善仓库主页信息

在仓库主页右侧 **About** 点击齿轮：

- **Description**：`河岸风云 · 军旗——用 Python + pygame 实现的策略棋盘游戏（单人 / 双人 / 局域网联机）`
- **Topics**：`board-game`, `pygame`, `python`, `strategy-game`, `lan-multiplayer`, `chinese-board-game`
- 勾选 **Issues**；如需讨论区可在 Settings 中开启 **Discussions**。

## 二、发布新版本

1. 更新版本号（保持三处一致）：
   - `安装包脚本/RiverChess.iss`：`MyAppVersion` 与 `VersionInfoVersion`
   - `安装包脚本/version_info.txt`：`filevers`、`prodvers`、`FileVersion`、`ProductVersion`
   - `README.md`：顶部 `version` 徽章与目录结构中的安装包文件名
2. 在 `CHANGELOG.md` 顶部新增对应版本的条目，并补上比较链接。
3. 本地运行 `python game/test_engine.py`，确认全部通过。
4. 提交改动：

   ```bash
   git add .
   git commit -m "release: v1.0.1"
   git push
   git tag v1.0.1
   git push origin v1.0.1
   ```

5. 等待 `Release` 工作流完成，并检查 Releases 页面上的安装包名称与版本号一致。

## 三、本地构建（与 CI 等效）

前置条件：Windows + Python 3.10 及以上 + [Inno Setup 6](https://jrsoftware.org/isinfo.php)。

```powershell
pip install -r requirements.txt pyinstaller
python -m PyInstaller 安装包脚本/RiverChess.spec --noconfirm --clean --distpath 发布/dist --workpath 发布/build
& "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" 安装包脚本/RiverChess.iss
```

产物：

- `发布/dist/RiverChess/RiverChess.exe`：免安装可执行目录（整个 `RiverChess` 文件夹需一起分发）
- `发布/RiverChess_Setup_v1.0.0.exe`：安装包

## 四、发布前检查清单

- [ ] `python game/test_engine.py` 输出 `ALL ENGINE TESTS PASSED`
- [ ] `python main.py` 可正常启动并完成一局（至少验证单人模式）
- [ ] `git status` 中不包含 `发布/`、`.tools/`、`__pycache__/`、`build/`、`dist/`
- [ ] 版本号在三处文件中一致，且与标签号一致（标签形如 `v1.0.0`）
- [ ] `CHANGELOG.md` 已记录本次变更
- [ ] Release 附件中包含 `RiverChess_Setup_vX.Y.Z.exe`
- [ ] 仓库 About 描述、Topics、许可证信息显示正确