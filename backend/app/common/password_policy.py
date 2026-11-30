"""
app/common/password_policy.py —— 密码复杂度与有效期策略

背景
----
安全设计文档声明"强密码策略（长度/复杂度/有效期）"，但此前没有代码落地，
pwd_update_time 字段只写不读。本模块补齐判定逻辑，供登录与改密接口调用。

设计取舍（重要）
----------------
1. 复杂度校验只在「改密」时强制。库内 10 个演示账号统一为 123456，
   若登录时强制复杂度会导致所有演示账号无法登录，故登录阶段只做
   「过期提示」，不拦截；改密接口则严格校验，保证新密码合规。
2. 有效期默认 90 天，可用环境变量 PASSWORD_MAX_DAYS 覆盖。
3. 策略开关不额外引入：复杂度始终生效（改密场景），过期只提示。

规则
----
- 长度：8 ~ 20 个字符；
- 复杂度：大写字母、小写字母、数字、特殊字符四类中至少命中三类；
- 不得与账号名相同，不得是纯数字／纯字母；
- 有效期：pwd_update_time 距今 > PASSWORD_MAX_DAYS 天视为需更换。
"""
import os
import re
import string
from datetime import datetime, timedelta

# 有效期天数，默认 90 天，可用环境变量覆盖
MAX_DAYS = int(os.getenv("PASSWORD_MAX_DAYS", "90"))
MIN_LEN = 8
MAX_LEN = 20
MIN_KINDS = 3  # 四类字符至少命中三类

_SPECIAL = "!@#$%^&*()-_=+[]{};:,.?/"


def validate_password_complexity(password: str, username: str = "") -> tuple[bool, str]:
    """
    校验密码复杂度。返回 (是否通过, 失败原因)；通过时原因为空串。
    """
    if not isinstance(password, str) or not password:
        return False, "密码不能为空"
    if len(password) < MIN_LEN or len(password) > MAX_LEN:
        return False, f"密码长度需在 {MIN_LEN}~{MAX_LEN} 位之间"
    if username and password.lower() == username.lower():
        return False, "密码不能与账号名相同"

    kinds = 0
    if any(c in string.ascii_lowercase for c in password):
        kinds += 1
    if any(c in string.ascii_uppercase for c in password):
        kinds += 1
    if any(c in string.digits for c in password):
        kinds += 1
    if any(c in _SPECIAL for c in password):
        kinds += 1
    if kinds < MIN_KINDS:
        return False, f"密码需包含大写字母/小写字母/数字/特殊字符中的至少 {MIN_KINDS} 类"

    # 纯数字或纯字母即使长度达标也不允许（如 12345678）
    if re.fullmatch(r"\d+", password) or re.fullmatch(r"[A-Za-z]+", password):
        return False, "密码不能是纯数字或纯字母"

    return True, ""


def is_password_expired(pwd_update_time) -> tuple[bool, int]:
    """
    判断密码是否超过有效期。返回 (是否过期, 已使用天数)。
    pwd_update_time 为 None 或类型异常时视为不过期（避免误伤演示账号）。
    """
    if not isinstance(pwd_update_time, datetime):
        return False, 0
    used_days = (datetime.now() - pwd_update_time).days
    return used_days > MAX_DAYS, used_days


def policy_info() -> dict:
    """给前端展示当前策略，避免前端硬编码规则造成契约漂移。"""
    return {
        "min_len": MIN_LEN,
        "max_len": MAX_LEN,
        "min_kinds": MIN_KINDS,
        "max_days": MAX_DAYS,
        "hint": f"{MIN_LEN}~{MAX_LEN} 位，大写/小写/数字/特殊字符至少 {MIN_KINDS} 类",
    }
