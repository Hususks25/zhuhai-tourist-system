"""
密码加密 SHA256 + salt 以及 JWT 工具

约定（全项目唯一实现，pwd_util.py 直接复用本模块，避免两套算法漂移）：
    摘要 = sha256(salt + 明文密码)，小写十六进制字符串

历史上本文件曾用 `password + salt` 且字符串写成了全角连字符 "utf‑8"，
调用即抛 LookupError: unknown encoding，且与 pwd_util 的算法顺序相反，
导致「同一个密码算出两种哈希」。本版已统一为 salt 在前、UTF-8 编码。
"""
import hashlib
import secrets
from datetime import datetime, timedelta

from jose import JWTError, jwt

from app.config.settings import settings


def generate_salt() -> str:
    """生成 32 位随机盐（16 字节 → 32 个十六进制字符，与 sys_user.password_salt 长度一致）"""
    return secrets.token_hex(16)


def get_password_hash(password: str, salt: str) -> str:
    """计算 sha256(salt + password) 的十六进制摘要"""
    raw = (salt or "") + (password or "")
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


# 兼容旧调用名：hash_password(plain_pwd, salt)
def hash_password(plain_pwd: str, salt: str) -> str:
    return get_password_hash(plain_pwd, salt)


def verify_password(password: str, salt: str, password_hash: str) -> bool:
    """校验密码（定时安全比较，避免按字符逐位短路）"""
    if password_hash is None:
        return False
    return secrets.compare_digest(get_password_hash(password, salt), str(password_hash))


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    """生成 JWT 访问令牌"""
    to_encode = dict(data)
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict | None:
    """解析 JWT，失败（过期 / 签名不对 / 格式错误）一律返回 None，不抛异常给上层"""
    if not token:
        return None
    try:
        return jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    except JWTError:
        return None
