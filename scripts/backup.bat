@echo off
chcp 65001 >nul
REM ============================================================
REM  backup.bat —— 数据库备份（Windows 双击即可运行）
REM  实际逻辑在 scripts/backup.sh，这里只负责找到 git bash 并转交
REM ============================================================
setlocal
set "SCRIPT_DIR=%~dp0"

set "BASH="
if exist "C:\Program Files\Git\bin\bash.exe" set "BASH=C:\Program Files\Git\bin\bash.exe"
if exist "C:\Program Files (x86)\Git\bin\bash.exe" set "BASH=C:\Program Files (x86)\Git\bin\bash.exe"
if exist "%LOCALAPPDATA%\Programs\Git\bin\bash.exe" set "BASH=%LOCALAPPDATA%\Programs\Git\bin\bash.exe"
if not defined BASH (
  where bash >nul 2>nul && set "BASH=bash"
)

if not defined BASH (
  echo [ERROR] 未找到 Git Bash。
  echo         请安装 Git for Windows，或直接手动执行：
  echo         "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysqldump.exe" -uroot -p --default-character-set=utf8mb4 --single-transaction --routines --triggers --databases zhuhai_tourism_db ^> backups\zhuhai_tourism_db.sql
  pause
  exit /b 2
)

"%BASH%" "%SCRIPT_DIR%backup.sh" %*
echo.
pause
