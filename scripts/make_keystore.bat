@echo off
chcp 65001 >nul
echo ====================================================
echo   学习尖塔 Android 固定签名密钥生成器（只做一次！）
echo ====================================================
echo.
echo 只要固定这一把密钥，以后打出来的每一个新版 APK 都可以直接覆盖安装，
echo 不会丢失你的好感度、错题本和已导入的 JSON 试卷卡带！
echo.
where keytool >nul 2>nul
if errorlevel 1 (
  echo [提示] 你的电脑没装 Java JDK（不影响云端编译）。
  echo 你可以直接使用默认生成的调试版 APK，或者装个 JDK 17 后再运行本脚本。
  pause
  exit /b 1
)
set /p KS_PASS=请设置一个密钥密码（至少 6 位，例如 123456）: 
keytool -genkey -v -keystore study-spire-release.jks -keyalg RSA -keysize 2048 -validity 10000 -alias studyspire -storepass %KS_PASS% -keypass %KS_PASS% -dname "CN=StudySpire, OU=App, O=StudySpire, L=Wuhan, ST=Hubei, C=CN"
if errorlevel 1 (
  echo 生成失败，请检查密码长度是否至少 6 位。
  pause
  exit /b 1
)
powershell -NoProfile -Command "[Convert]::ToBase64String([IO.File]::ReadAllBytes('study-spire-release.jks')) | Out-File -Encoding ascii keystore_base64.txt"
echo.
echo ====================================================
echo   生成成功！请打开 GitHub 仓库 Settings - Secrets - Actions
echo   添加以下 4 个 Secret：
echo   1. ANDROID_KEYSTORE_BASE64  = keystore_base64.txt 里的全部文字
echo   2. ANDROID_KEYSTORE_PASS    = %KS_PASS%
echo   3. ANDROID_KEY_ALIAS        = studyspire
echo   4. ANDROID_KEY_PASS         = %KS_PASS%
echo.
echo   注意：study-spire-release.jks 请自己备份好，切勿上传到公开仓库！
echo ====================================================
pause
