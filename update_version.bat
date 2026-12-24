@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ====================================================
echo   学习尖塔 · 一键发新版工具 (PWA + APK + EXE)
echo ====================================================
echo.
if "%~1"=="" (
  python scripts/sync_web.py
) else (
  python scripts/sync_web.py "%~1"
)
if errorlevel 1 (
  echo.
  echo 同步失败，请检查是否安装了 Python，或直接把新版 HTML 文件拖到本脚本图标上！
  pause
  exit /b 1
)
echo.
set /p DO_PUSH=是否立刻推送到 GitHub 自动更新手机/电脑 PWA？(Y/N，默认 Y): 
if /i "%DO_PUSH%"=="N" (
  echo 已完成本地同步。
  pause
  exit /b 0
)
for /f "usebackq delims=" %%v in (`python -c "import json; print(json.load(open('web/version.json'))['version'])"`) do set APP_VER=%%v
git add web/ package.json src-tauri/
git commit -m "chore: update Study Spire to v%APP_VER%"
git push
echo.
set /p DO_TAG=是否同时云端编译新版 Android APK 和 Windows EXE？(Y/N，默认 N): 
if /i "%DO_TAG%"=="Y" (
  git tag -f v%APP_VER%
  git push origin v%APP_VER% --force
  echo 已触发云端打包！2~4 分钟后在 GitHub Releases 页面下载新版 APK 和 EXE。
)
echo.
echo 全部完成！约 30 秒后打开手机/电脑已安装的 PWA 即可自动弹出更新提示。
pause
