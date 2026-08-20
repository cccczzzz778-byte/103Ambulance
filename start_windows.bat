@echo off
setlocal
cd /d %~dp0
if not exist .env copy .env.example .env >nul
echo [103] Docker xizmatlari ishga tushirilmoqda...
docker compose up -d --build
if errorlevel 1 (
  echo Docker ishlamadi. Docker Desktop ishga tushganini tekshiring.
  pause
  exit /b 1
)
echo.
echo Tayyor: http://localhost:8080
echo TV:     http://localhost:8080/tv.html
start http://localhost:8080
pause
