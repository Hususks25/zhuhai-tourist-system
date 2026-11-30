"""
密码哈希工具（对外入口）

真正的实现放在 app.common.auth，这里只做转发，保证「算哈希」和「验哈希」
全项目只有一处实现。此前本文件与 auth.py 各写一份、且加盐顺序相反，
同一密码会算出两种摘要，是登录对不上的根因之一。
"""
import secrets

from app.common.auth import get_password_hash

__all__ = ["hash_password", "verify_password"]


def hash_password(plain_pwd: str, salt: str) -> str:
    """密码哈希：sha256(salt + 明文密码)"""
    return get_password_hash(plain_pwd, salt)


def verify_password(plain_pwd: str, salt: str, password_hash: str) -> bool:
    """校验密码：常量时间比较，避免长度/前缀不同导致的时间差"""
    if password_hash is None:
        return False
    return secrets.compare_digest(hash_password(plain_pwd, salt), str(password_hash))
