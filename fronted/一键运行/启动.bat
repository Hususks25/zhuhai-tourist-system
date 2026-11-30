@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0.."

echo.
echo   ================================================
echo    Zhuhai Culture ^& Tourism Data System  /  Frontend
echo   ================================================
echo.

where node >nul 2>nul
if errorlevel 1 (
  echo   [X] Node.js not found.
  echo       Please install Node.js 18+ first:  https://nodejs.org/
  echo.
  pause
  exit /b 1
)

if not exist node_modules (
  echo   [1/2] Installing dependencies ^(first run, 1-3 min^)...
  call npm install
  if errorlevel 1 (
    echo.
    echo   [X] npm install failed. Check your network / npm registry.
    pause
    exit /b 1
  )
  echo.
)

echo   [2/2] Starting dev server...
echo         Browser will open  http://localhost:5180
echo         Close this window to stop the server.
echo.
start "" cmd /c "timeout /t 5 >nul & start http://localhost:5180"
call npm run dev

echo.
echo   Server stopped.
pause
