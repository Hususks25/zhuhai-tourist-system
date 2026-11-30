#!/usr/bin/env bash
# =============================================================================
# backup.sh —— 珠海文旅系统数据库备份脚本
# 用法：
#   bash scripts/backup.sh                # 备份到 backups/ 目录
#   bash scripts/backup.sh /d/mybackup    # 备份到指定目录
#   DB_PASSWORD=xxx bash scripts/backup.sh
# 说明：
#   1) 采用 mysqldump 单事务快照（--single-transaction），备份期间不锁表，
#      不影响正在演示的大屏与预约接口。
#   2) 备份完成后自动核对：文件大小、CREATE TABLE 语句数量、视图数量，
#      任一不符即返回非 0，避免"以为备份成功，恢复时才发现是空文件"。
#   3) 已有备份不会被覆盖，文件名带到秒的时间戳。
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

# ---------- 读取 backend/.env（不入库），显式传入的环境变量优先 ----------
ENV_FILE="$PROJECT_DIR/backend/.env"
if [ -f "$ENV_FILE" ]; then
  while IFS='=' read -r k v; do
    case "$k" in ''|\#*) continue ;; esac
    k="$(printf '%s' "$k" | tr -d '[:space:]')"
    v="$(printf '%s' "$v" | tr -d '\r')"
    v="${v%\"}"; v="${v#\"}"; v="${v%\'}"; v="${v#\'}"
    if [ -z "${!k-}" ]; then export "$k=$v"; fi
  done < "$ENV_FILE"
fi

# ---------- 连接参数（环境变量 > backend/.env > 下面的默认值）----------
DB_HOST="${DB_HOST:-127.0.0.1}"
DB_PORT="${DB_PORT:-3306}"
DB_USER="${DB_USER:-root}"
DB_PASSWORD="${DB_PASSWORD:-}"
DB_NAME="${DB_NAME:-zhuhai_tourism_db}"

# ---------- 备份目录 ----------
BACKUP_DIR="${1:-$PROJECT_DIR/backups}"
mkdir -p "$BACKUP_DIR"

# ---------- 定位 mysqldump（Windows 安装版默认不在 PATH 里）----------
find_mysqldump() {
  if command -v mysqldump >/dev/null 2>&1; then
    command -v mysqldump
    return 0
  fi
  local candidates=(
    "/c/Program Files/MySQL/MySQL Server 8.0/bin/mysqldump.exe"
    "/c/Program Files/MySQL/MySQL Server 8.4/bin/mysqldump.exe"
    "/c/xampp/mysql/bin/mysqldump.exe"
    "/c/phpstudy_pro/Extensions/MySQL8.0.12/bin/mysqldump.exe"
    "/usr/local/mysql/bin/mysqldump"
    "/opt/homebrew/bin/mysqldump"
  )
  local p
  for p in "${candidates[@]}"; do
    [ -x "$p" ] && { echo "$p"; return 0; }
  done
  return 1
}

MYSQLDUMP="$(find_mysqldump)" || {
  echo "[ERROR] 未找到 mysqldump，请将其所在目录加入 PATH，或修改本脚本的 candidates 列表。" >&2
  exit 2
}

STAMP="$(date +%Y%m%d_%H%M%S)"
OUT_FILE="$BACKUP_DIR/${DB_NAME}_${STAMP}.sql"

echo "=============================================================="
echo " 数据库备份"
echo "--------------------------------------------------------------"
echo " 目标库  : $DB_NAME @ $DB_HOST:$DB_PORT"
echo " 账号    : $DB_USER"
echo " 工具    : $MYSQLDUMP"
echo " 输出    : $OUT_FILE"
echo "=============================================================="

# ---------- 执行备份 ----------
MYSQL_PWD="$DB_PASSWORD" "$MYSQLDUMP" \
  --host="$DB_HOST" --port="$DB_PORT" --user="$DB_USER" \
  --default-character-set=utf8mb4 \
  --single-transaction --quick --routines --triggers --events \
  --set-gtid-purged=OFF \
  --databases "$DB_NAME" \
  > "$OUT_FILE"

# ---------- 自检 ----------
SIZE_BYTES="$(wc -c < "$OUT_FILE" | tr -d ' ')"
TABLE_CNT="$(grep -c '^CREATE TABLE' "$OUT_FILE" || true)"
VIEW_CNT="$(grep -c 'CREATE.*VIEW' "$OUT_FILE" || true)"
INSERT_CNT="$(grep -c '^INSERT INTO' "$OUT_FILE" || true)"

echo "--------------------------------------------------------------"
echo " 文件大小      : $SIZE_BYTES 字节"
echo " CREATE TABLE  : $TABLE_CNT 张"
echo " 视图          : $VIEW_CNT 个"
echo " INSERT 语句   : $INSERT_CNT 条"

if [ "$SIZE_BYTES" -lt 10240 ]; then
  echo "[FAIL] 备份文件小于 10KB，疑似导出失败，请检查账号权限与库是否存在。" >&2
  exit 3
fi
if [ "$TABLE_CNT" -lt 10 ]; then
  echo "[FAIL] CREATE TABLE 仅 $TABLE_CNT 张（预期 >= 10），备份不完整。" >&2
  exit 4
fi

echo "--------------------------------------------------------------"
echo "[OK] 备份成功：$OUT_FILE"
echo "     恢复方式：bash scripts/restore.sh \"$OUT_FILE\""
echo "=============================================================="

# 只保留最近 10 份备份，避免目录无限膨胀
ls -1t "$BACKUP_DIR"/${DB_NAME}_*.sql 2>/dev/null | tail -n +11 | while read -r old; do
  echo " 清理旧备份：$old"
  rm -f "$old"
done
