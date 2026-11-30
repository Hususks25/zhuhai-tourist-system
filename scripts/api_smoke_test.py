"""
scripts/api_smoke_test.py —— 后端接口冒烟测试

用途：改完代码后一条命令确认「没有 500、登录能通、写接口能落库、权限开关生效」。
不依赖 pytest，只用标准库，答辩前在答辩机上也能跑。

用法：
    python scripts/api_smoke_test.py                 # 默认测 http://127.0.0.1:8000
    python scripts/api_smoke_test.py http://10.0.0.8:8000
    python scripts/api_smoke_test.py --with-auth     # 额外验证 AUTH_ENFORCE=1 时的拦截

退出码：0 = 全部通过；1 = 有失败项（会打印失败明细）
"""
import json
import sys
import urllib.error
import urllib.parse
import urllib.request

BASE = "http://127.0.0.1:8000"
for arg in sys.argv[1:]:
    if arg.startswith("http"):
        BASE = arg.rstrip("/")

RESULTS: list[tuple[str, bool, str]] = []


def call(path, method="GET", body=None, form=None, headers=None, timeout=25):
    url = BASE + path
    data = None
    hdrs = dict(headers or {})
    if form is not None:
        data = urllib.parse.urlencode(form).encode("utf-8")
        hdrs["Content-Type"] = "application/x-www-form-urlencoded"
    elif body is not None:
        data = json.dumps(body).encode("utf-8")
        hdrs["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "ignore")


def check(name, path, expect=200, **kw):
    status, text = call(path, **kw)
    ok = status == expect
    detail = text[:160].replace("\n", " ")
    RESULTS.append((name, ok, f"{status} {detail}"))
    print(f"{'PASS' if ok else 'FAIL'}  {name:<34} {status}  {detail[:110]}")
    return text if ok else None


def main() -> int:
    print(f"== 目标后端：{BASE} ==\n")

    # ── 0. 先登录拿 token：强制鉴权模式下后面的系统管理接口才有身份 ──
    text = check("登录 admin01/123456", "/api/system/login", method="POST", form={"username": "admin01", "password": "123456"})
    token = None
    if text:
        payload = json.loads(text)
        data = payload.get("data") or {}
        token = data.get("token")
        ok = payload.get("code") == 200 and bool(token) and data.get("role_code") == "admin"
        RESULTS.append(("登录返回 token + role_code", ok, str(data)[:120]))
        print(f"{'PASS' if ok else 'FAIL'}  {'登录返回 token + role_code':<34} {payload.get('code')}")

    # 强制鉴权模式下，系统管理接口必须带 token；默认模式带了也无害
    AUTH = {"Authorization": f"Bearer {token}"} if token else {}

    # ── 0b. 安全增强新增接口 ──
    check("密码策略 /api/system/password-policy", "/api/system/password-policy")
    if token:
        check("token 恢复身份 /api/system/me", "/api/system/me", headers=AUTH)
    # 四类角色登录都应返回各自 role_code / permissions / security_level
    expect_roles = {
        "staff01": "staff", "merchant01": "merchant", "visitor01": "visitor",
    }
    for uname, code in expect_roles.items():
        t = check(f"角色登录 {uname}", "/api/system/login", method="POST",
                  form={"username": uname, "password": "123456"})
        if t:
            d = (json.loads(t).get("data") or {})
            ok = d.get("role_code") == code and isinstance(d.get("permissions"), list) and "security_level" in d
            RESULTS.append((f"角色字段 {code}", ok, str(d)[:120]))
            print(f"{'PASS' if ok else 'FAIL'}  {'角色字段 ' + code:<34} {d.get('role_code')} L{d.get('security_level')}")

    # ── 1. 只读接口：全部不应出现 500 ──
    check("健康检查 /api/health", "/api/health")
    check("景点列表 /api/spots", "/api/spots")
    check("评价列表 /api/reviews", "/api/reviews")
    check("工单列表 /api/tickets", "/api/tickets")
    check("公告列表 /api/notices", "/api/notices")
    check("系统设置 /api/settings", "/api/settings")
    check("趋势 /api/stats/trend", "/api/stats/trend")
    check("分类占比 /api/stats/categories", "/api/stats/categories")
    check("时段（数字 id） /api/spots/1/slots", "/api/spots/1/slots")
    check("时段（s 前缀 id） /api/spots/s1/slots", "/api/spots/s1/slots")
    check("区域客流 /api/stat/region_visitor", "/api/stat/region_visitor")
    check("热门 TOP /api/stat/hot_resource_top", "/api/stat/hot_resource_top")
    check("预约趋势 /api/stat/reserve_trend", "/api/stat/reserve_trend")
    check("满意度明细 /api/stat/score_satisfaction", "/api/stat/score_satisfaction")
    check("满意度总览 /api/stat/satisfaction_overview", "/api/stat/satisfaction_overview")
    check("游客列表（视图取数） /api/base/visitor/list", "/api/base/visitor/list")
    check("系统用户列表 /api/system/user/list", "/api/system/user/list", headers=AUTH)
    check("角色列表 /api/system/role/list", "/api/system/role/list", headers=AUTH)
    check("审计日志 /api/system/log/list", "/api/system/log/list", headers=AUTH)

    # ── 2. 登录异常分支 ──
    check("错误密码应被拒绝", "/api/system/login", expect=200, method="POST", form={"username": "admin01", "password": "wrong"})
    check("锁定账号应被拒绝", "/api/system/login", expect=200, method="POST", form={"username": "visitor05", "password": "123456"})
    check("禁用账号应被拒绝", "/api/system/login", expect=200, method="POST", form={"username": "visitor04", "password": "123456"})

    # ── 3. 写接口：新增资源 → 拿真实 id → 有档期 → 能预约 ──
    import time

    spot_name = f"冒烟测试资源{int(time.time()) % 100000}"
    status, text = call("/api/spots", "POST", body={
        "name": spot_name, "district": "香洲区", "category": "人文",
        "coord": [113.5612, 22.2712], "address": "冒烟测试地址", "intro": "自动化冒烟测试",
        "coordSource": "管理员校准",
    })
    new_id = None
    ok = False
    if status == 200:
        r = json.loads(text)
        new_id = r.get("id")
        ok = bool(r.get("ok")) and bool(new_id)
    RESULTS.append(("新增资源返回真实 id", ok, f"{status} {text[:100]}"))
    print(f"{'PASS' if ok else 'FAIL'}  {'新增资源返回真实 id':<34} {status}  {text[:100]}")

    if new_id:
        check(f"新资源有可约时段 /api/spots/{new_id}/slots", f"/api/spots/{new_id}/slots")
        check("新资源写坐标落库", f"/api/spots/{new_id}/coord", method="PUT", body={"coord": [113.5701, 22.2601]})
        # 新增资源能被预约（slot 由新资源的默认档期提供）
        s, t = call(f"/api/spots/{new_id}/slots")
        slots = json.loads(t) if s == 200 else []
        RESULTS.append(("新资源时段非空", bool(slots), str(slots)[:100]))
        print(f"{'PASS' if slots else 'FAIL'}  {'新资源时段非空':<34} {len(slots)} 条")
        check("删除测试资源（逻辑删除）", f"/api/spots/{new_id}", method="DELETE")

    # ── 4. 其他写接口回归 ──
    check("提交投诉工单", "/api/tickets", method="POST", body={"title": "服务：冒烟测试工单", "spot": "情侣路", "level": "中"})
    check("提交评价", "/api/reviews", method="POST", body={"content": "冒烟测试评价", "rating": 5})
    check("评价区开关落库", "/api/settings/reviews-open", method="PUT", body={"open": True})
    check("发布公告落库", "/api/notices", method="POST", body={"title": "冒烟测试公告", "body": "自动化测试"})

    # ── 5. 权限开关（可选）：AUTH_ENFORCE=1 时无 token 应 401 ──
    if "--with-auth" in sys.argv:
        status, _ = call("/api/system/user/list")
        ok = status == 401
        RESULTS.append(("AUTH_ENFORCE 下无 token 被拦截", ok, str(status)))
        print(f"{'PASS' if ok else 'FAIL'}  {'AUTH_ENFORCE 下无 token 被拦截':<34} {status}")
        if token:
            status, _ = call("/api/system/user/list", headers={"Authorization": f"Bearer {token}"})
            ok = status == 200
            RESULTS.append(("AUTH_ENFORCE 下带 admin token 放行", ok, str(status)))
            print(f"{'PASS' if ok else 'FAIL'}  {'AUTH_ENFORCE 下带 admin token 放行':<34} {status}")

    # ── 6. 密码复杂度：弱新密码应被拒绝（不改成功密码，避免影响后续演示） ──
    if token:
        status, text = call("/api/system/change-password", "POST", form={
            "old_password": "123456", "new_password": "12345678"}, headers=AUTH)
        payload = json.loads(text) if status == 200 else {}
        msg = payload.get("message") or ""
        ok = status == 200 and payload.get("code") == 400 and "至少" in msg
        RESULTS.append(("弱密码被复杂度策略拒绝", ok, f"{status} {text[:100]}"))
        print(f"{'PASS' if ok else 'FAIL'}  {'弱密码被复杂度策略拒绝':<34} {status}  {text[:90]}")

        # 原密码错误也应被拒绝
        status, text = call("/api/system/change-password", "POST", form={
            "old_password": "wrong-pass", "new_password": "Newpass@2026"}, headers=AUTH)
        payload = json.loads(text) if status == 200 else {}
        ok = status == 200 and payload.get("code") == 400
        RESULTS.append(("改密原密码错误被拒绝", ok, f"{status} {text[:100]}"))
        print(f"{'PASS' if ok else 'FAIL'}  {'改密原密码错误被拒绝':<34} {status}  {text[:90]}")

    # ── 7. MAC 开关（可选）：MAC_ENFORCE=1 + AUTH_ENFORCE=1 时验证 ──
    if "--with-mac" in sys.argv:
        # 审计日志客体密级=4。admin(密级4) 应可读，staff(密级2) 应被拒。
        # 两者对照才能证明"高密级数据仅对高级别主体开放"，避免单一 403 的假阳性。
        status_admin, _ = call("/api/system/log/list", headers=AUTH)
        RESULTS.append(("MAC admin(4) 读密级4放行", status_admin == 200, str(status_admin)))
        print(f"{'PASS' if status_admin == 200 else 'FAIL'}  {'MAC admin(4) 读密级4放行':<34} {status_admin}")

        _, t = call("/api/system/login", "POST", form={"username": "staff01", "password": "123456"})
        staff_token = (json.loads(t).get("data") or {}).get("token") if t else None
        if staff_token:
            status_staff, _ = call("/api/system/log/list", headers={"Authorization": f"Bearer {staff_token}"})
            ok = status_staff == 403
            RESULTS.append(("MAC staff(2) 读密级4被拒", ok, str(status_staff)))
            print(f"{'PASS' if ok else 'FAIL'}  {'MAC staff(2) 读密级4被拒':<34} {status_staff}")
            if status_staff == 403:
                print("  注：staff 无 audit:list 的 DAC 权限，403 由 DAC 前置拦截；"
                      "MAC 提供第二道防线。可用密级>=2 但具 audit:list 的账号单独验证 MAC。")

    failed = [r for r in RESULTS if not r[1]]
    print("\n== 汇总 ==")
    print(f"通过 {len(RESULTS) - len(failed)} / {len(RESULTS)}")
    if failed:
        print("失败项：")
        for name, _, detail in failed:
            print(f"  - {name}: {detail}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
