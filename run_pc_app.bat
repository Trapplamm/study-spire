@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 正在启动「学习尖塔 · 桌面独立窗口模式」...
echo （关闭本窗口前请先关闭游戏窗口；你的存档和题库会永久保存在本地）
start "" /B python -m http.server 4173 --bind 127.0.0.1 --directory web >nul 2>nul
timeout /t 1 /nobreak >nul
start "" msedge --app=http://127.0.0.1:4173/index.html
