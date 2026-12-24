# 学习尖塔 · Study Spire 跨平台软件工程（手机 + 电脑 + 秒更新）

这套工程已经内置了最新的 **`V115`** 完整游戏，支持三种形态同时运行，**全端存档、错题本、已导入 `.json` 试卷卡带互不丢失**：

1. **PWA 离线独立应用（推荐日常高频更新用！）**：手机（Android / iPad）和电脑都能一键安装到桌面，无浏览器地址栏、完全离线运行，**每次 `git push` 后 30 秒自动弹窗静默更新**，一周更十个版本也不用重装。
2. **Android 原生 `.apk`（Capacitor 6）**：云端 GitHub Actions 自动编译，走 `https://localhost`，完美支持 `.json` 卡带导入、IndexedDB 存档、物理返回键防误退。
3. **Windows 原生 `.exe`（Tauri v2）**：云端自动产出免安装便携版 `.exe` + 安装版 `Setup.exe`，体积仅约 30 MB，调用 Win11 原生 WebView2，双击秒开。

---

## 零配置体验（解压立刻在电脑上当软件玩）
直接双击根目录的 **`run_pc_app.bat`**，会自动用无边框独立窗口打开学习尖塔（完全离线、无地址栏、存档自动保存）。

---

## 首次部署到 GitHub（只需做一次，全程约 3 分钟）

1. 在 GitHub 新建一个仓库（例如 `study-spire`）。
2. 解压本压缩包，在 `StudySpire-App` 文件夹里打开终端推送代码：
   ```bash
   git init
   git add .
   git commit -m "init Study Spire v1.1.5"
   git branch -M main
   git remote add origin https://github.com/你的用户名/你的仓库名.git
   git push -u origin main
   ```
3. **开启自动部署 PWA（手机/iPad/电脑自动热更核心）**：
   - 打开 GitHub 仓库 → **Settings** → **Pages** → Build and deployment 的 Source 选择 **`GitHub Actions`**。
   - 约 30 秒后，打开 `https://你的用户名.github.io/你的仓库名/`：
     - **Android Chrome / Edge**：点菜单 → **「安装应用 / 添加到主屏幕」** → 获得独立桌面图标与全屏窗口。
     - **iPad / iPhone Safari**：点分享 → **「添加到主屏幕」** → 独立全屏离线运行。
     - **Windows Edge / Chrome**：点地址栏右侧的 **安装图标** → 固定到任务栏，跟原生桌面软件一模一样。
4. **开启云端自动打包 `.apk` 和 `.exe`**：
   - 打开 GitHub 仓库 → **Actions** → 选中 **`Build Android APK & Windows EXE`** → 点 **`Run workflow`**。
   - 等 3~5 分钟，去仓库右侧 **Releases** 页面直接下载：
     - `StudySpire-Android-v1.1.5.apk`
     - `StudySpire-Windows-Portable-v1.1.5.exe`
     - `StudySpire-Windows-Setup-v1.1.5.exe`
   - *（进阶）如果你长期用 `.apk` 覆盖更新，建议运行一次 `scripts/make_keystore.bat` 并按提示在 GitHub Secrets 填入 4 个签名密钥，保证每次新 APK 签名一致、覆盖安装绝不丢档。*

---

## 以后每周发新版（10 秒搞定！）

以后每次改出新的 `study_spire_v116.html`、`v117.html`：

1. 直接把新版 HTML 文件**拖到 `update_version.bat` 图标上**（或在终端执行 `python scripts/sync_web.py study_spire_v116.html`）。
2. 脚本会自动注入离线壳、递增版本号并推送到 GitHub：
   - **30 秒后**：手机和电脑上已安装的 PWA 打开时，底部自动弹出暗金横条 **「✦ 发现学习尖塔新版本 · 立即更新」**，点一下秒变新版，**所有存档和题库 100% 保留**！
   - 攒到大版本想重打 `.apk` / `.exe` 时，在脚本提示「是否同时云端编译」时输入 **`Y`** 即可自动推送 tag 并生成新安装包。
