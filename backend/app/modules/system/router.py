"""
app/modules/system/router.py
系统管理模块：登录、用户、角色、审计日志

本版修复（2026-11-28 复核）：
1. user/list、role/list、log/list 三处 `list(rows)` 直接序列化 RowMapping，
   FastAPI 会抛 `RowMapping is not JSON serializable` → 500。
   改为 `[dict(r) for r in rows]` 并统一走 convert_row 处理 Decimal/date。
2. 登录用的 JWT 密钥原先在本文件里又写死了一份（且带全角连字符），
   与 settings.JWT_SECRET_KEY 不一致，token 发出去没人能验证。
   改为统一从 app.common.auth / settings 取。
3. 登录成功后补写 last_login_time 与审计日志（原任务 6 要求的登录审计缺这一步）。
4. 响应里补出 role_code / 权限列表，供前端和答辩演示「四类角色」使用；
   原有字段 token / username / user_id 保持不变。
"""
import datetime
import json

from fastapi import APIRouter, Depends, Form
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.common.auth import create_access_token, generate_salt
from app.common.db import get_db
from app.common.logger import add_operation_log
from app.common.perm import require_permission, require_security_level
from app.common.password_policy import (
    is_password_expired,
    policy_info,
    validate_password_complexity,
)
from app.common.pwd_util import hash_password, verify_password
from app.common.response import resp_success, resp_fail

router = APIRouter(prefix="/api/system", tags=["系统管理模块"])

# 登录失败次数阈值：达到后锁定账号（与 05 测试数据里 visitor05 的 status=2 对应）
MAX_LOGIN_FAIL = 5


def _jsonable(v):
    """BIGINT/DECIMAL/DATETIME 等类型转成 JSON 可序列化的原生类型"""
    if v is None or isinstance(v, (str, int, float, bool)):
        return v
    if isinstance(v, datetime.datetime):
        return v.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(v, datetime.date):
        return v.isoformat()
    if isinstance(v, datetime.timedelta):
        return str(v)
    if isinstance(v, bytes):
        return v.decode("utf-8", "ignore")
    return float(v) if hasattr(v, "as_integer_ratio") or type(v).__name__ == "Decimal" else str(v)


def convert_row(row) -> dict:
    """RowMapping → dict（关键修复：直接 list(rows) 会 500）"""
    return {k: _jsonable(v) for k, v in dict(row).items()}


def _role_permissions(db: Session, role_id: int) -> tuple[str, list[str], int]:
    row = db.execute(text("""
        SELECT role_code, role_name, api_permission, security_level
        FROM sys_role_permission
        WHERE role_id = :rid AND is_deleted = 0
    """), {"rid": role_id}).mappings().first()
    if not row:
        return "", [], 0
    try:
        perms = json.loads(row["api_permission"] or "[]")
    except (ValueError, TypeError):
        perms = []
    return (
        row["role_code"] or "",
        perms if isinstance(perms, list) else [],
        int(row["security_level"] or 0),
    )


@router.post("/login")
def login(
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    """系统用户登录，form-data 表单提交账号密码，返回 JWT token"""
    sql_stmt = text("SELECT * FROM sys_user WHERE username=:uname AND is_deleted=0")
    user = db.execute(sql_stmt, {"uname": username}).mappings().fetchone()
    if user is None:
        return resp_fail(message="用户名不存在")

    if int(user["status"] or 0) != 1:
        return resp_fail(message="账号已被禁用或锁定，请联系系统管理员")

    if not verify_password(
        plain_pwd=password,
        salt=user["password_salt"] or "",
        password_hash=user["password_hash"],
    ):
        # 失败计数：达到阈值即锁号，并留审计痕迹（同一事务提交）
        try:
            db.execute(text("""
                UPDATE sys_user
                SET login_fail_count = login_fail_count + 1,
                    status = CASE WHEN login_fail_count + 1 >= :max THEN 2 ELSE status END
                WHERE user_id = :uid
            """), {"max": MAX_LOGIN_FAIL, "uid": user["user_id"]})
            add_operation_log(
                db,
                user_id=int(user["user_id"]),
                username=user["username"],
                operation_type="login",
                target_table="sys_user",
                target_id=int(user["user_id"]),
                operation_detail=f"登录失败：密码错误（累计第 {int(user['login_fail_count'] or 0) + 1} 次）",
                result=0,
            )
            db.commit()
        except Exception:
            db.rollback()
        return resp_fail(message="密码错误")

    role_code, perms, security_level = _role_permissions(db, int(user["role_id"] or 0))

    # 密码过期只提示、不拦截：演示账号统一 123456 且创建时间较久，
    # 若在此硬性拒绝会导致全部账号无法登录，破坏答辩演示。
    expired, used_days = is_password_expired(user["pwd_update_time"])

    payload = {
        # python-jose 校验时要求 sub 必须是字符串，写成 int 会让后续
        # jwt.decode 抛「Subject must be a string」，token 发出去也验不过
        "sub": str(int(user["user_id"])),
        "username": user["username"],
        "user_type": int(user["user_type"] or 0),
        "role_id": int(user["role_id"] or 0),
        "role_code": role_code,
        "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=24),
    }
    token = create_access_token(payload, expires_delta=datetime.timedelta(hours=24))

    # 登录成功：重置失败次数、记录登录时间、写审计日志（同一事务）
    try:
        db.execute(text("""
            UPDATE sys_user
            SET last_login_time = NOW(), login_fail_count = 0
            WHERE user_id = :uid
        """), {"uid": user["user_id"]})
        add_operation_log(
            db,
            user_id=int(user["user_id"]),
            username=user["username"],
            operation_type="login",
            target_table="sys_user",
            target_id=int(user["user_id"]),
            operation_detail=f"{role_code or '未知角色'}登录系统",
            result=1,
        )
        db.commit()
    except Exception:
        db.rollback()

    return resp_success(data={
        "token": token,
        "username": user["username"],
        "user_id": int(user["user_id"]),
        "real_name": user["real_name"],
        "role_code": role_code,
        "permissions": perms,
        "security_level": security_level,
        "password_expired": expired,
        "password_used_days": used_days,
    })


@router.get("/password-policy", summary="查询密码策略（供前端展示，避免规则漂移）")
def get_password_policy():
    return resp_success(data=policy_info())


@router.post("/change-password", summary="修改当前账号密码（带复杂度校验与审计）")
def change_password(
    old_password: str = Form(...),
    new_password: str = Form(...),
    user: dict | None = Depends(require_permission("user:update")),
    db: Session = Depends(get_db),
):
    """
    修改当前登录账号密码。要求：
    - 已登录（AUTH_ENFORCE 开启时由 require_permission 保证；关闭时 user 可能为 None，此时拒绝）；
    - 旧密码正确；
    - 新密码通过复杂度策略；
    - 成功后写审计日志并更新 pwd_update_time。
    """
    if user is None:
        return resp_fail(code=401, message="修改密码需先登录")
    uid = int(user["user_id"])
    row = db.execute(text(
        "SELECT username, password_hash, password_salt FROM sys_user "
        "WHERE user_id = :uid AND is_deleted = 0"
    ), {"uid": uid}).mappings().first()
    if row is None:
        return resp_fail(code=404, message="账号不存在")

    if not verify_password(old_password, row["password_salt"] or "", row["password_hash"]):
        # 失败也留审计痕迹
        try:
            add_operation_log(db, uid, row["username"], "update", "sys_user", uid,
                              "修改密码失败：原密码错误", result=0)
            db.commit()
        except Exception:
            db.rollback()
        return resp_fail(code=400, message="原密码错误")

    ok, reason = validate_password_complexity(new_password, row["username"])
    if not ok:
        try:
            add_operation_log(db, uid, row["username"], "update", "sys_user", uid,
                              f"修改密码失败：{reason}", result=0)
            db.commit()
        except Exception:
            db.rollback()
        return resp_fail(code=400, message=reason)

    salt = generate_salt()
    db.execute(text(
        "UPDATE sys_user SET password_hash = :h, password_salt = :s, "
        "pwd_update_time = NOW(), login_fail_count = 0 WHERE user_id = :uid"
    ), {"h": hash_password(new_password, salt), "s": salt, "uid": uid})
    add_operation_log(db, uid, row["username"], "update", "sys_user", uid,
                      "修改密码成功", result=1)
    db.commit()
    return resp_success(message="密码修改成功，请使用新密码登录")


@router.get("/me", summary="用 token 换取当前用户信息（前端身份恢复）")
def current_user(user: dict | None = Depends(require_permission("user:list"))):
    """前端刷新页面后凭 token 恢复登录态；未登录返回 code=401。"""
    if user is None:
        return resp_fail(code=401, message="未登录")
    return resp_success(data=user)


@router.get("/user/list")
def sys_user_list(
    db: Session = Depends(get_db),
    _: dict | None = Depends(require_permission("user:list")),
):
    sql_stmt = text("""
        SELECT u.user_id, u.username, u.real_name, u.user_type, u.status,
               u.role_id, r.role_code, r.role_name, u.create_time, u.last_login_time
        FROM sys_user u
        LEFT JOIN sys_role_permission r ON r.role_id = u.role_id
        WHERE u.is_deleted = 0
        ORDER BY u.user_id;
    """)
    rows = db.execute(sql_stmt).mappings().all()
    return resp_success(data=[convert_row(r) for r in rows])


@router.get("/role/list")
def sys_role_list(
    db: Session = Depends(get_db),
    _: dict | None = Depends(require_permission("role:list")),
):
    sql_stmt = text("SELECT * FROM sys_role_permission ORDER BY role_id;")
    rows = db.execute(sql_stmt).mappings().all()
    data = []
    for r in rows:
        item = convert_row(r)
        # 权限码在库里是 JSON 字符串，这里额外给出数组形态，前端免二次解析
        for k in ("menu_permission", "api_permission"):
            raw = item.get(k)
            try:
                item[k.replace("_permission", "_permissions")] = json.loads(raw) if raw else []
            except (ValueError, TypeError):
                item[k.replace("_permission", "_permissions")] = []
        data.append(item)
    return resp_success(data=data)


@router.get("/log/list")
def sys_log_list(
    limit: int | None = None,
    username: str | None = None,
    operation_type: str | None = None,
    target_table: str | None = None,
    db: Session = Depends(get_db),
    _: dict | None = Depends(require_permission("audit:list")),
    # 审计日志属高密级客体（密级4）：MAC 开启时仅限密级 >= 4 的主体读取。
    __: dict | None = Depends(require_security_level(4, mode="read")),
):
    """
    审计日志查询。新增三个可选筛选参数（按人 / 按操作类型 / 按表），
    不传时行为与改造前一致：全表倒序。limit 不传则返回全部，保持兼容。
    """
    where, params = ["1=1"], {}
    if username:
        where.append("username = :uname")
        params["uname"] = username
    if operation_type:
        where.append("operation_type = :otype")
        params["otype"] = operation_type
    if target_table:
        where.append("target_table = :tbl")
        params["tbl"] = target_table

    sql = f"""
        SELECT log_id, user_id, username, operation_type, target_table, target_id,
               operation_detail, ip_address, result, create_time
        FROM sys_operation_log
        WHERE {' AND '.join(where)}
        ORDER BY create_time DESC, log_id DESC
    """
    if limit is not None and limit > 0:
        sql += " LIMIT :lim"
        params["lim"] = min(int(limit), 1000)

    rows = db.execute(text(sql), params).mappings().all()
    return resp_success(data=[convert_row(r) for r in rows])
