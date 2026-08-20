@echo off
setlocal
chcp 65001 >nul
title Publish 103Ambulance to GitHub

echo ==========================================
echo  103 Emergency Control -> GitHub Publisher
echo ==========================================
echo.

where git >nul 2>&1
if errorlevel 1 (
  echo [XATO] Git topilmadi.
  echo Git for Windows o'rnating: https://git-scm.com/download/win
  pause
  exit /b 1
)

cd /d "%~dp0"

if not exist ".git" (
  echo [1/6] Git repository yaratilmoqda...
  git init
) else (
  echo [1/6] Git repository mavjud.
)

echo [2/6] Main branch sozlanmoqda...
git branch -M main

echo [3/6] Remote sozlanmoqda...
git remote remove origin >nul 2>&1
git remote add origin https://github.com/cccczzzz778-byte/103Ambulance.git

echo [4/6] Fayllar staging qilinmoqda...
git add .

git diff --cached --quiet
if not errorlevel 1 (
  echo [5/6] Yangi o'zgarish yo'q, commit o'tkazib yuborildi.
) else (
  echo [5/6] Commit yaratilmoqda...
  git commit -m "Initial release: 103 Emergency Control v1.0"
  if errorlevel 1 (
    echo.
    echo [ESLATMA] Git ism/email so'rasa, quyidagilarni bajaring:
    echo   git config --global user.name "Your Name"
    echo   git config --global user.email "your@email.com"
    echo So'ng publish_to_github.bat ni qayta ishga tushiring.
    pause
    exit /b 1
  )
)

echo [6/6] GitHub'ga push qilinmoqda...
echo GitHub login oynasi chiqsa, o'z akkauntingiz bilan tasdiqlang.
git push -u origin main

if errorlevel 1 (
  echo.
  echo [XATO] Push amalga oshmadi.
  echo Agar repository ichida oldindan README yoki boshqa commit bo'lsa:
  echo   git pull origin main --rebase
  echo   git push -u origin main
  pause
  exit /b 1
)

echo.
echo ==========================================
echo  TAYYOR! Repository:
echo  https://github.com/cccczzzz778-byte/103Ambulance
echo ==========================================
pause
