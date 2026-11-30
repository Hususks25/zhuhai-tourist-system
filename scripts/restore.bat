@echo off
chcp 65001 >nul
REM ============================================================
REM  restore.bat —— 数据库恢复（Windows 双击即可运行）
REM  用法：把要恢复的 .sql 文件拖到本文件上，或用命令行传参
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
  echo         请安装 Git for Windows，或手动执行：
  echo         "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -uroot -p --default-character-set=utf8mb4 ^< 备份文件.sql
  pause
  exit /b 2
)

if "%~1"=="" (
  echo 可用备份：
  dir /b /o-d "%SCRIPT_DIR%..\backups\*.sql" 2>nul
  echo.
  set /p "FILE=请输入备份文件完整路径："
) else (
  set "FILE=%~1"
)

"%BASH%" "%SCRIPT_DIR%restore.sh" "%FILE%"
echo.
pause
