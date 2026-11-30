#!/usr/bin/env bash
# =============================================================================
# restore.sh —— 珠海文旅系统数据库恢复脚本
# 用法：
#   bash scripts/restore.sh backups/zhuhai_tourism_db_20260101_120000.sql
#   bash scripts/restore.sh <文件> --yes      # 跳过二次确认（自动化演练用）
# 说明：
#   1) 恢复前会把"当前库"先做一次安全备份（backups/pre_restore_*.sql），
#      万一恢复的文件选错了，还能退回原状态。
#   2) 恢复后自动对比恢复前后的行数（visitor/reservation/review 等核心表），
#      并输出对比表，作为恢复演练凭据。
#   3) 需要 DROP / CREATE 库的权限（root 默认具备）。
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

DB_HOST="${DB_HOST:-127.0.0.1}"
DB_PORT="${DB_PORT:-3306}"
DB_USER="${DB_USER:-root}"
DB_PASSWORD="${DB_PASSWORD:-}"
DB_NAME="${DB_NAME:-zhuhai_tourism_db}"

BACKUP_FILE="${1:-}"
AUTO_YES="${2:-}"

if [ -z "$BACKUP_FILE" ]; then
  echo "用法: bash scripts/restore.sh <备份文件.sql> [--yes]" >&2
  echo "" >&2
  echo "可用备份：" >&2
  ls -1t "$PROJECT_DIR"/backups/*.sql 2>/dev/null | head -10 >&2 || echo "  （backups/ 目录为空，请先执行 bash scripts/backup.sh）" >&2
  exit 1
fi
[ -f "$BACKUP_FILE" ] || { echo "[ERROR] 备份文件不存在：$BACKUP_FILE" >&2; exit 1; }

find_mysql_bin() {
  local name="$1"
  if command -v "$name" >/dev/null 2>&1; then command -v "$name"; return 0; fi
  local candidates=(
    "/c/Program Files/MySQL/MySQL Server 8.0/bin/$name.exe"
    "/c/Program Files/MySQL/MySQL Server 8.4/bin/$name.exe"
    "/c/xampp/mysql/bin/$name.exe"
    "/c/phpstudy_pro/Extensions/MySQL8.0.12/bin/$name.exe"
    "/usr/local/mysql/bin/$name"
  )
  local p
  for p in "${candidates[@]}"; do [ -x "$p" ] && { echo "$p"; return 0; }; done
  return 1
}

MYSQL="$(find_mysql_bin mysql)" || { echo "[ERROR] 未找到 mysql 客户端" >&2; exit 2; }
MYSQLDUMP="$(find_mysql_bin mysqldump)" || true

echo "=============================================================="
echo " 数据库恢复"
echo "--------------------------------------------------------------"
echo " 目标库    : $DB_NAME @ $DB_HOST:$DB_PORT"
echo " 备份文件  : $BACKUP_FILE"
echo "=============================================================="

# ---------- 二次确认 ----------
if [ "$AUTO_YES" != "--yes" ]; then
  echo ""
  echo "⚠️  此操作会删除并重建数据库 $DB_NAME 中的全部数据！"
  read -r -p "确认继续？输入 yes 回车：" ans
  [ "$ans" = "yes" ] || { echo "已取消。"; exit 1; }
fi

# ---------- 恢复前：记录当前行数 + 安全备份 ----------
CORE_TABLES=(visitor tourism_resource open_slot reservation review complaint sys_user)

count_rows() {
  MYSQL_PWD="$DB_PASSWORD" "$MYSQL" -h "$DB_HOST" -P "$DB_PORT" -u "$DB_USER" -N -B \
    -e "SELECT COUNT(*) FROM \`$DB_NAME\`.\`$1\`;" 2>/dev/null || echo "NA"
}

echo ""
echo "--- 恢复前行数 ---"
declare -a BEFORE=()
for t in "${CORE_TABLES[@]}"; do
  n="$(count_rows "$t")"; BEFORE+=("$n")
  printf "  %-18s %s\n" "$t" "$n"
done

mkdir -p "$PROJECT_DIR/backups"
PRE_FILE="$PROJECT_DIR/backups/pre_restore_$(date +%Y%m%d_%H%M%S).sql"
if [ -n "$MYSQLDUMP" ]; then
  echo ""
  echo "--- 恢复前安全备份 -> $PRE_FILE ---"
  MYSQL_PWD="$DB_PASSWORD" "$MYSQLDUMP" \
    --host="$DB_HOST" --port="$DB_PORT" --user="$DB_USER" \
    --default-character-set=utf8mb4 --single-transaction --quick \
    --routines --triggers --events --set-gtid-purged=OFF \
    --databases "$DB_NAME" > "$PRE_FILE" && echo "  [OK] 已生成 $(wc -c < "$PRE_FILE" | tr -d ' ') 字节"
fi

# ---------- 执行恢复 ----------
echo ""
echo "--- 正在导入 ---"
MYSQL_PWD="$DB_PASSWORD" "$MYSQL" -h "$DB_HOST" -P "$DB_PORT" -u "$DB_USER" \
  --default-character-set=utf8mb4 < "$BACKUP_FILE"
echo "  [OK] 导入完成"

# ---------- 恢复后：核对 ----------
echo ""
echo "--- 恢复后行数对比 ---"
printf "  %-18s %10s %10s %10s\n" "表" "恢复前" "恢复后" "结论"
FAIL=0
for i in "${!CORE_TABLES[@]}"; do
  t="${CORE_TABLES[$i]}"
  after="$(count_rows "$t")"
  before="${BEFORE[$i]}"
  if [ "$after" = "NA" ]; then
    verdict="缺失!"
    FAIL=1
  elif [ "$after" = "0" ]; then
    verdict="空表!"
    FAIL=1
  else
    verdict="正常"
  fi
  printf "  %-18s %10s %10s %10s\n" "$t" "$before" "$after" "$verdict"
done

TBL_CNT="$(MYSQL_PWD="$DB_PASSWORD" "$MYSQL" -h "$DB_HOST" -P "$DB_PORT" -u "$DB_USER" -N -B \
  -e "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='$DB_NAME' AND table_type='BASE TABLE';")"
VIEW_CNT="$(MYSQL_PWD="$DB_PASSWORD" "$MYSQL" -h "$DB_HOST" -P "$DB_PORT" -u "$DB_USER" -N -B \
  -e "SELECT COUNT(*) FROM information_schema.views WHERE table_schema='$DB_NAME';")"
echo ""
echo "  基表数量：$TBL_CNT    视图数量：$VIEW_CNT"

if [ "$FAIL" -ne 0 ]; then
  echo ""
  echo "[FAIL] 存在缺失或空表，恢复异常。可用恢复前备份回退：$PRE_FILE" >&2
  exit 5
fi

echo ""
echo "[OK] 恢复成功，核心表数据校验通过。"
echo "=============================================================="
