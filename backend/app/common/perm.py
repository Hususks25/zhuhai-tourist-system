"""
app/common/perm.py —— 基于 sys_user / sys_role_permission 的接口权限校验

四类角色（游客 / 文旅商户 / 景区工作人员 / 系统管理员）的菜单与接口权限
早就写在 sys_role_permission.api_permission 里，但此前没有任何代码去读它，
所以「角色权限表」只是一张静态表。本模块补上读取与判定这一层。

开关
----
默认 AUTH_ENFORCE=0（关闭）：接口行为与改造前完全一致，不登录也能访问，
用于保证前端大屏、答辩演示、Postman 直连都不会因为缺少 token 而被拦。

需要演示「越权拦截」时，启动前设置环境变量：
    set AUTH_ENFORCE=1        （Windows cmd）
    export AUTH_ENFORCE=1     （bash）
开启后 /api/system/* 需要携带 `Authorization: Bearer <token>`，且角色需具备
对应 api_permission 权限码，否则返回 401 / 403。

权限码示例（与 sys_role_permission.api_permission 中的字符串一致）：
    user:list  user:add  user:update  user:disable
    role:list  role:update  audit:list  backup:exec  restore:exec  stat:all
"""
import json
import os

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.common.auth import decode_access_token
from app.common.db import get_db

AUTH_ENFORCE = os.getenv("AUTH_ENFORCE", "0").strip().lower() in {"1", "true", "yes", "on"}

# MAC（强制存取控制）开关：默认关闭，保持现有接口行为不变。
# 开启后按 sys_role_permission.security_level 做级别匹配：
#   - 读规则（no read up）：主体级别 >= 客体密级才可读；
#   - 写规则（no write down）：主体级别 <= 客体密级才可写。
# 演示方式：set AUTH_ENFORCE=1 且 set MAC_ENFORCE=1 后启动后端。
MAC_ENFORCE = os.getenv("MAC_ENFORCE", "0").strip().lower() in {"1", "true", "yes", "on"}


def _load_permissions(db: Session, role_id: int) -> tuple[str, set[str], int]:
    """读取角色的 role_code、权限码集合与安全级别"""
    row = db.execute(text("""
        SELECT role_code, api_permission, security_level
        FROM sys_role_permission
        WHERE role_id = :rid AND is_deleted = 0 AND status = 1
    """), {"rid": role_id}).mappings().first()
    if not row:
        return "", set(), 0
    try:
        perms = set(json.loads(row["api_permission"] or "[]"))
    except (ValueError, TypeError):
        perms = set()
    return row["role_code"] or "", perms, int(row["security_level"] or 0)


def get_current_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> dict | None:
    """
    解析 Authorization 头得到当前登录用户。

    - 没有 token：返回 None（未开启强制鉴权时视为游客，接口照旧放行）
    - token 无效/过期：返回 None
    - token 有效：返回 {user_id, username, role_id, role_code, permissions}
    """
    if not authorization:
        return None
    token = authorization.split(" ", 1)[1].strip() if authorization.lower().startswith("bearer ") else authorization.strip()
    payload = decode_access_token(token)
    if not payload:
        return None

    try:
        user_id = int(payload.get("sub"))
    except (TypeError, ValueError):
        return None

    row = db.execute(text("""
        SELECT user_id, username, real_name, user_type, role_id, status
        FROM sys_user
        WHERE user_id = :uid AND is_deleted = 0
    """), {"uid": user_id}).mappings().first()
    if not row or int(row["status"] or 0) != 1:
        return None

    role_code, perms, security_level = _load_permissions(db, int(row["role_id"] or 0))
    return {
        "user_id": int(row["user_id"]),
        "username": row["username"],
        "real_name": row["real_name"],
        "user_type": int(row["user_type"] or 0),
        "role_id": int(row["role_id"] or 0),
        "role_code": role_code,
        # 必须是 list：set 无法被 JSONResponse 序列化，
        # /api/system/me 直接把它塞进 data 时会抛 TypeError → 500
        "permissions": sorted(perms),
        "security_level": security_level,
    }


def require_permission(permission: str):
    """
    生成一个依赖：要求当前用户具备 permission 权限码。

    AUTH_ENFORCE 关闭时直接放行（返回 None），因此挂到既有接口上不会改变现有行为。
    """

    def _checker(user: dict | None = Depends(get_current_user)) -> dict | None:
        if not AUTH_ENFORCE:
            return user
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="未登录或登录已过期，请先调用 /api/system/login 获取 token",
                headers={"WWW-Authenticate": "Bearer"},
            )
        if user["role_code"] == "admin":
            return user
        if permission not in user["permissions"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"角色「{user['role_code']}」没有 {permission} 权限",
            )
        return user

    return _checker


def require_security_level(object_level: int, mode: str = "read"):
    """
    生成一个 MAC 依赖：按安全级别做强制存取控制。

    - object_level：客体（数据/资源）的安全密级，1~4；
    - mode='read' ：读规则 no-read-up，要求主体级别 >= 客体密级；
    - mode='write'：写规则 no-write-down，要求主体级别 <= 客体密级。

    MAC_ENFORCE 或 AUTH_ENFORCE 未开启时直接放行（返回 user），
    因此挂到既有接口上不会改变默认演示行为。
    """
    if mode not in {"read", "write"}:
        raise ValueError("mode 只能是 read 或 write")

    def _checker(user: dict | None = Depends(get_current_user)) -> dict | None:
        if not (MAC_ENFORCE and AUTH_ENFORCE):
            return user
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="MAC 已启用：未登录或 token 无效",
                headers={"WWW-Authenticate": "Bearer"},
            )
        # admin 为系统最高级，读写均放行（绕过常规 MAC 约束，符合管理员职责）
        if user["role_code"] == "admin":
            return user
        subject = int(user.get("security_level") or 0)
        if mode == "read" and subject < object_level:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"MAC 拒绝读取：主体密级 {subject} < 客体密级 {object_level}",
            )
        if mode == "write" and subject > object_level:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"MAC 拒绝写入：主体密级 {subject} > 客体密级 {object_level}",
            )
        return user

    return _checker
