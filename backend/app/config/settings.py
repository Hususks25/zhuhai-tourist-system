# app/config/settings.py
"""
运行配置。

⚠️ 安全约定（2026-11-30 修订）
------------------------------
原实现把数据库口令、JWT 密钥直接写成字符串常量，一提交到 GitHub 就等于公开；
即使只是本机 root/root，也会被自动化扫描器抓走，且换环境时必然改代码。

现在统一改为「环境变量优先、.env 次之、内置默认值兜底」：

    优先级： 进程环境变量  >  backend/.env  >  下面的默认值

- 默认值只保留「本地演示可用」的非机密内容（主机/端口/库名/用户名），
  数据库口令默认空字符串，JWT 密钥默认值仅供本地跑通，对外部署必须覆盖。
- 真实口令写在 backend/.env（已在 .gitignore 中排除），模板见 backend/.env.example。
"""
import os
from pathlib import Path
from urllib.parse import quote_plus

BACKEND_DIR = Path(__file__).resolve().parents[2]   # …/backend
ENV_FILE = BACKEND_DIR / ".env"


def _load_env_file(path: Path) -> None:
    """
    轻量 .env 读取（不引入 python-dotenv 依赖）。

    规则：KEY=VALUE，忽略空行与 # 注释，允许 KEY="VALUE" / KEY='VALUE'；
    已存在的进程环境变量不会被覆盖，保证 `set DB_PASSWORD=xxx` 始终优先。
    """
    if not path.is_file():
        return
    try:
        # 兼容 Windows 记事本保存的 UTF-8 BOM
        content = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return

    for raw in content.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_env_file(ENV_FILE)


def _env_str(key: str, default: str) -> str:
    value = os.getenv(key)
    return default if value is None else value.strip()


def _env_int(key: str, default: int) -> int:
    try:
        return int(os.getenv(key, "").strip() or default)
    except (TypeError, ValueError):
        return default


# ---------------- 数据库 ----------------
DB_HOST = _env_str("DB_HOST", "127.0.0.1")
DB_PORT = _env_int("DB_PORT", 3306)
DB_USER = _env_str("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")      # 默认空口令；本机/服务器口令写进 .env
DB_NAME = _env_str("DB_NAME", "zhuhai_tourism_db")

# ---------------- JWT ----------------
# 默认值仅供本地演示；对外部署前务必在 .env 里换成随机长字符串。
JWT_SECRET_KEY = _env_str(
    "JWT_SECRET_KEY",
    "dev-only-change-me-zhuhai-tourism-2026",
)
JWT_ALGORITHM = _env_str("JWT_ALGORITHM", "HS256")
JWT_ACCESS_TOKEN_EXPIRE_MINUTES = _env_int("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", 120)

# 口令里可能含 @ : / ? # 等字符，拼 DSN 前必须转义，否则会解析出错
SQLALCHEMY_DATABASE_URL = (
    f"mysql+pymysql://{quote_plus(DB_USER)}:{quote_plus(DB_PASSWORD)}"
    f"@{DB_HOST}:{DB_PORT}/{DB_NAME}?charset=utf8mb4"
)


# 封装成 settings 对象，解决 ImportError 导入失败
class AppSettings:
    DATABASE_URL = SQLALCHEMY_DATABASE_URL
    DB_HOST = DB_HOST
    DB_PORT = DB_PORT
    DB_USER = DB_USER
    DB_PASSWORD = DB_PASSWORD
    DB_NAME = DB_NAME
    JWT_SECRET_KEY = JWT_SECRET_KEY
    JWT_ALGORITHM = JWT_ALGORITHM
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES = JWT_ACCESS_TOKEN_EXPIRE_MINUTES


settings = AppSettings()
