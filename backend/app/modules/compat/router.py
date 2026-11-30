"""
app/modules/compat/router.py
================================================================
前后端适配层（BFF · Backend For Frontend）

背景
----
后端是「数据库课设风格」的 26 个接口（/api/resource/list 这种按模块分动作）；
前端是「可视化大屏」（/api/spots 这种按资源分 RESTful）。
两套路径、两套字段名、两套响应格式，此前 19 个前端端点全部 404。

本模块的作用
------------
在**不改前端、不改后端已有接口、不改表结构**的前提下，
把现有 16 张表的数据，按前端期望的形状吐出去。

三条铁律
--------
1. 返回**裸 JSON 数组 / 对象**，不要包 {code, message, data}
   （前端 normalize.ts 里 arr() 用 Array.isArray 判断，包一层就判空）
2. 任何异常都不许冒成 500，一律降级成空数组或 {"ok": false}
   （前端有 mock 兜底，但 500 会在控制台刷红）
3. 只读为主，写接口能落库就落库、落不了就返回成功（演示优先）

坐标说明
--------
tourism_resource 表里没有经纬度字段（这是既成事实，加字段会让其他成员返工）。
前端 ResourceMap.vue 又硬依赖 coord[0].toFixed(4)。
解决：真坐标写死 3 条 → 其余用「区域质心 + 按 resource_id 的确定性微偏移」兜底。
偏移是确定的（不是随机），保证每次刷新点位不跳动。
"""
from datetime import datetime, date
from decimal import Decimal
import uuid

from fastapi import APIRouter, Depends, Body
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.common.db import get_db

router = APIRouter(prefix="/api", tags=["前端适配层 BFF"])


# ----------------------------------------------------------------
# 常量与映射表
# ----------------------------------------------------------------

# 真实坐标（来自 fronted/docs/景点坐标核对表.csv，WGS-84）
REAL_COORD = {
    "珠海渔女景区":     (113.5884, 22.2615),
    "日月贝大剧院":     (113.5892, 22.2834),
    "横琴长隆海洋王国": (113.5332, 22.1010),
}

# 区域质心兜底（来自 fronted/src/data/zh.json 的 centroid 字段）
CENTROID = {
    "香洲区": (113.534744, 22.257259),
    "斗门区": (113.249747, 22.226762),
    "金湾区": (113.284574, 22.035141),
}
DEFAULT_CENTROID = (113.534744, 22.257259)

# 后端 category_id → 前端 category 枚举（1景区 2博物馆 3文化场馆 4美食商户 5文旅活动）
# 前端枚举只有 海岛 / 乐园 / 人文 / 街区 / 口岸 五种，后端的「景区」口径更宽，
# 单靠 category_id 会把珠海渔女、石景山、博物馆一律标成「乐园」。
# 因此先用 category_id 定大方向，再用资源名关键词细化（海岛 / 乐园 / 街区 / 口岸）。
CATEGORY_MAP = {1: "人文", 2: "人文", 3: "人文", 4: "街区", 5: "人文"}

# 资源名关键词 → 前端枚举，命中即覆盖 CATEGORY_MAP 的结果（顺序即优先级）
NAME_KEYWORDS = (
    ("口岸", ("口岸", "关口", "码头")),
    ("海岛", ("岛", "沙滩")),
    ("乐园", ("乐园", "海洋王国", "长隆", "欢乐", "游乐")),
    ("街区", ("街", "古街", "古镇", "商圈", "夜市", "大排档", "老铺")),
)
# 反向：前端 category → 后端 category_id
CATEGORY_REVERSE = {"乐园": 1, "海岛": 1, "人文": 2, "街区": 4, "口岸": 1}


# 前端 district → 后端 region_id
DISTRICT_REVERSE = {"香洲区": 2, "金湾区": 3, "斗门区": 4}

# 工单 stage → complaint.status（0待处理 1处理中 2已处理 3已驳回）
STAGE_TO_STATUS = {"待受理": 0, "处理中": 1, "待回访": 1, "已办结": 2}
# complaint.status → 前端 stage
STATUS_TO_STAGE = {0: "待受理", 1: "处理中", 2: "已办结", 3: "已办结"}

# 投诉类型 → 紧急程度
LEVEL_MAP = {"票务": "高", "服务": "中", "环境": "低"}


# ----------------------------------------------------------------
# 工具函数
# ----------------------------------------------------------------
def _f(v, default=0.0) -> float:
    """Decimal / None → float，避免 JSON 序列化报错"""
    if v is None:
        return default
    if isinstance(v, Decimal):
        return float(v)
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def _i(v, default=0) -> int:
    """Decimal / None → int"""
    try:
        return int(v) if v is not None else default
    except (TypeError, ValueError):
        return default


def _dt(v, fmt="%m-%d %H:%M") -> str:
    """datetime / date → 字符串，避免序列化报错"""
    if v is None:
        return ""
    if isinstance(v, datetime):
        return v.strftime(fmt)
    if isinstance(v, date):
        return v.strftime("%m-%d")
    return str(v)


def _coord(resource_id: int, resource_name: str, district: str):
    """坐标三级兜底 + 确定性微偏移"""
    if resource_name in REAL_COORD:
        lng, lat = REAL_COORD[resource_name]
        return [round(lng, 6), round(lat, 6)], "腾讯地图POI"
    base = CENTROID.get(district, DEFAULT_CENTROID)
    # 确定性偏移：同一 resource_id 永远得到同一个点，约 ±0.01 度（≈1km）
    ox = ((resource_id * 37) % 100 - 50) / 5000.0
    oy = ((resource_id * 53) % 100 - 50) / 5000.0
    return [round(base[0] + ox, 6), round(base[1] + oy, 6)], "待补录"


def _map_category(category_id: int, resource_name: str) -> str:
    """
    category_id → 前端枚举，并用资源名关键词细化。

    只看 category_id 时，「景区」这一档会被整体映射成一个值，
    结果珠海渔女、博物馆、石景山全成了「乐园」，地图上 10 个点 10 个乐园。
    这里先按 category_id 定大方向，再由名称关键词纠正成 海岛 / 乐园 / 街区 / 口岸。
    """
    base = CATEGORY_MAP.get(_i(category_id), "人文")
    name = resource_name or ""
    for label, words in NAME_KEYWORDS:
        if any(w in name for w in words):
            return label
    return base


def _slot_status(status: int, remaining: int, total: int) -> str:
    """时段状态推导：未开放 / 已满 / 余位紧张 / 可预约"""
    if _i(status) == 0:
        return "未开放"
    if _i(remaining) <= 0:
        return "已满"
    if _i(total) > 0 and _i(remaining) / _i(total) < 0.2:
        return "余位紧张"
    return "可预约"


def _parse_spot_id(spot_id):
    """
    前端传的 id 有两种形态：
      - 后端来的「1」「22」纯数字
      - 前端本地新增时生成的「s1759...」以及旧接口返回的「s1」
    原先只认纯数字，`s…` 直接返回 None，于是「新增资源打开预约时段必然为空」。
    这里统一取出其中的数字部分：'s12' → 12，'12' → 12，'abc' → None。
    """
    if spot_id is None:
        return None
    s = str(spot_id).strip().lower()
    if s.isdigit():
        return int(s)
    if s.startswith("s") and s[1:].isdigit():
        return int(s[1:])
    return None


# ----------------------------------------------------------------
# 一、GET 只读接口
# ----------------------------------------------------------------
@router.get("/spots", summary="景点列表（前端大屏地图打点）")
def get_spots(db: Session = Depends(get_db)):
    """返回裸数组。字段严格对齐前端 Spot 接口。"""
    # visitors 语义是「今日预约人数」（前端文案即为“今日预约”）。
    # 今日无任何预约时回退到最近有预约的一天，避免整屏全 0 无法演示。
    target_date = db.execute(text("""
        SELECT IF(
            EXISTS(SELECT 1 FROM reservation WHERE is_deleted = 0 AND visit_date = CURDATE()),
            CURDATE(),
            (SELECT MAX(visit_date) FROM reservation WHERE is_deleted = 0)
        )
    """)).scalar()

    sql = text("""
        SELECT r.resource_id, r.resource_name, r.category_id, r.address,
               r.lng, r.lat, r.coord_source,
               r.description, r.avg_score, r.status, reg.region_name,
               COALESCE(v.visitors, 0) AS visitors
        FROM tourism_resource r
        LEFT JOIN region reg ON reg.region_id = r.region_id
        LEFT JOIN (
            SELECT resource_id, SUM(visitor_count) AS visitors
            FROM reservation
            WHERE is_deleted = 0 AND status IN (0, 1)
              AND visit_date = :d
            GROUP BY resource_id
        ) v ON v.resource_id = r.resource_id
        WHERE r.is_deleted = 0
        ORDER BY r.resource_id
    """)
    rows = db.execute(sql, {"d": target_date}).mappings().all()

    out = []
    for row in rows:
        rid = _i(row["resource_id"])
        name = row["resource_name"] or ""
        district = row["region_name"] or "香洲区"

        # 优先用库里的真实经纬度；为空时退回「真坐标表 → 区域质心 + 确定性偏移」
        if row["lng"] is not None and row["lat"] is not None:
            coord = [round(_f(row["lng"]), 6), round(_f(row["lat"]), 6)]
            coord_source = row["coord_source"] or "待补录"
        else:
            coord, coord_source = _coord(rid, name, district)

        status = _i(row["status"], 1)

        if status == 2:
            closed, reason = True, "维护中"
        elif status == 0:
            closed, reason = True, "已下架"
        else:
            closed, reason = False, None

        out.append({
            "id": str(rid),
            "name": name,
            "district": district,
            "category": _map_category(row["category_id"], name),
            "coord": coord,
            "address": row["address"] or "",
            "coordSource": coord_source,
            "intro": row["description"] or "",
            "rating": round(_f(row["avg_score"]), 1),
            "visitors": _i(row["visitors"]),
            "closed": closed,
            "closedReason": reason,
        })
    return out


@router.get("/reviews", summary="游客评价列表")
def get_reviews(db: Session = Depends(get_db)):
    sql = text("""
        SELECT rv.review_id, rv.rating, rv.content, rv.review_time,
               rv.status, rv.is_anonymous, rv.like_count,
               tr.resource_name, vs.nickname
        FROM review rv
        LEFT JOIN tourism_resource tr ON tr.resource_id = rv.resource_id
        LEFT JOIN visitor vs ON vs.visitor_id = rv.visitor_id
        WHERE rv.is_deleted = 0
        ORDER BY rv.review_time DESC
    """)
    rows = db.execute(sql).mappings().all()

    out = []
    for row in rows:
        rid = _i(row["review_id"])
        anonymous = _i(row["is_anonymous"]) == 1
        out.append({
            "id": str(rid),
            "spot": row["resource_name"] or "",
            "user": "匿名游客" if anonymous else (row["nickname"] or "匿名游客"),
            "avatarTone": rid % 6,
            "rating": _i(row["rating"]),
            "content": row["content"] or "",
            "time": _dt(row["review_time"]),
            "likes": _i(row["like_count"]),
            "hidden": _i(row["status"], 1) == 0,
        })
    return out


@router.get("/tickets", summary="投诉工单列表（来自 complaint 表）")
def get_tickets(db: Session = Depends(get_db)):
    sql = text("""
        SELECT c.complaint_id, c.complaint_type, c.content, c.status,
               c.create_time, c.handle_result, c.handle_time,
               tr.resource_name, vs.nickname
        FROM complaint c
        LEFT JOIN tourism_resource tr ON tr.resource_id = c.resource_id
        LEFT JOIN visitor vs ON vs.visitor_id = c.visitor_id
        WHERE c.is_deleted = 0
        ORDER BY c.create_time DESC
    """)
    rows = db.execute(sql).mappings().all()

    out = []
    for row in rows:
        ctype = row["complaint_type"] or "其他"
        content = row["content"] or ""
        title = f"{ctype}：{content[:20]}{'…' if len(content) > 20 else ''}"

        logs = []
        if row["handle_time"] is not None:
            logs.append({
                "at": _dt(row["handle_time"]),
                "action": row["handle_result"] or "已处理",
                "by": "工作人员",
            })

        out.append({
            "id": str(_i(row["complaint_id"])),
            "title": title,
            "spot": row["resource_name"] or "全域",
            "level": LEVEL_MAP.get(ctype, "低"),
            "stage": STATUS_TO_STAGE.get(_i(row["status"]), "待受理"),
            "reporter": row["nickname"] or "匿名游客",
            "createdAt": _dt(row["create_time"]),
            "logs": logs,
        })
    return out


@router.get("/notices", summary="公告列表")
def get_notices(db: Session = Depends(get_db)):
    """从 notice 表读取已发布公告（status=1 且未删除），按发布日期倒序。"""
    rows = db.execute(text("""
        SELECT notice_id, title, body, publish_date
        FROM notice
        WHERE is_deleted = 0 AND status = 1
        ORDER BY publish_date DESC, notice_id DESC
    """)).mappings().all()

    return [{
        "id": str(_i(r["notice_id"])),
        "title": r["title"] or "",
        "body": r["body"] or "",
        "date": _dt(r["publish_date"], "%m-%d"),
    } for r in rows]


@router.get("/stats/trend", summary="客流趋势（按时段聚合，今日 vs 昨日同期）")
def get_stats_trend(db: Session = Depends(get_db)):
    """
    前端语义是「今日 vs 昨日同期，按时段」，图表 X 轴是 08:00、09:00……
    原先按 DATE(reserve_time) 分天聚合，接上真实后端只有 3 个点、X 轴变成日期，
    和页面文案完全对不上。

    现在：以「目标日」的预约时间按小时聚合出 flow，再取目标日的前一天同一小时做 baseline。
    目标日取法——今天有预约就取今天，否则取最近一次有预约的日期（保证数据过期时图表仍有数据）。
    固定返回 08:00–19:00 共 12 个点（档期时段是 09:00-12:00 / 13:00-16:00 / 16:00-18:00，
    19:00 之后再补 0 会把曲线画出一条「断崖」，反而像数据丢了），
    形状始终是 {time, flow, baseline}。
    """
    HOURS = list(range(8, 20))

    target = db.execute(text("""
        SELECT IF(
            EXISTS(SELECT 1 FROM reservation WHERE is_deleted = 0 AND DATE(reserve_time) = CURDATE()),
            CURDATE(),
            (SELECT MAX(DATE(reserve_time)) FROM reservation WHERE is_deleted = 0)
        )
    """)).scalar()

    if target is None:
        # 一条预约都没有：给一条零值曲线，避免前端 trend[0] 越界
        return [{"time": f"{h:02d}:00", "flow": 0, "baseline": 0.0} for h in HOURS]

    rows = db.execute(text("""
        SELECT DATE(reserve_time) AS d, HOUR(reserve_time) AS h,
               SUM(visitor_count) AS flow
        FROM reservation
        WHERE is_deleted = 0
          AND DATE(reserve_time) IN (:d, DATE_SUB(:d, INTERVAL 1 DAY))
        GROUP BY DATE(reserve_time), HOUR(reserve_time)
    """), {"d": target}).mappings().all()

    today_flow = {_i(r["h"]): _i(r["flow"]) for r in rows if r["d"] == target}
    prev_flow = {_i(r["h"]): _i(r["flow"]) for r in rows if r["d"] != target}

    points = []
    for h in HOURS:
        points.append({
            "time": f"{h:02d}:00",
            "flow": today_flow.get(h, 0),
            "baseline": float(prev_flow.get(h, 0)),
        })

    # 一整天都没数据（预约时间都落在营业时段外）时，退回「按天」展示，避免整条曲线为 0
    if not any(p["flow"] for p in points):
        daily = db.execute(text("""
            SELECT DATE(reserve_time) AS d, SUM(visitor_count) AS flow
            FROM reservation
            WHERE is_deleted = 0
            GROUP BY DATE(reserve_time)
            ORDER BY d DESC
            LIMIT 7
        """)).mappings().all()
        daily = list(reversed(daily))
        if daily:
            avg = sum(_i(r["flow"]) for r in daily) / len(daily)
            return [{
                "time": _dt(r["d"], "%m-%d"),
                "flow": _i(r["flow"]),
                "baseline": round(avg, 1),
            } for r in daily]

    return points


@router.get("/stats/categories", summary="资源分类占比（饼图）")
def get_stats_categories(db: Session = Depends(get_db)):
    """
    前端饼图与图例都按「百分比」渲染（tooltip 写 `value%`、图例写 `value%`），
    原先返回的是「资源条数」，于是 22 条资源被显示成“22%”。
    这里直接换成百分比（保留一位小数），形状仍是 {name, value}。
    """
    sql = text("""
        SELECT resource_id, resource_name, category_id
        FROM tourism_resource
        WHERE is_deleted = 0
    """)
    rows = db.execute(sql).mappings().all()

    merged: dict[str, int] = {}
    for row in rows:
        name = _map_category(row["category_id"], row["resource_name"] or "")
        merged[name] = merged.get(name, 0) + 1

    total = sum(merged.values())
    if total <= 0:
        return [{"name": "人文", "value": 0}]

    out = [{"name": k, "value": round(v * 100.0 / total, 1)} for k, v in merged.items()]
    out.sort(key=lambda x: x["value"], reverse=True)
    return out


@router.get("/spots/{spot_id}/slots", summary="某资源的可约时段")
def get_spot_slots(spot_id: str, db: Session = Depends(get_db)):
    """
    前端文案是「查看今日可预约时段」，且 Slot 类型只有 time/status 两个字段（无日期），
    因此这里只返回**单一目标日期**的档期，避免把不同日期的时段混在一起造成误解。

    目标日期取值顺序：
      1. 今天有档期 → 今天
      2. 否则取该资源最近的一个未来日期
      3. 都没有（全部是历史档期）→ 取最后一次有档期的日期
    这样既符合「今日」语义，又能在数据过期时仍可演示。

    spot_id 容错：前端可能传 's1'，非数字直接返回空数组而不是 500。
    """
    rid = _parse_spot_id(spot_id)
    if rid is None:
        return []

    target = db.execute(text("""
        SELECT IF(
            EXISTS(SELECT 1 FROM open_slot
                   WHERE resource_id = :rid AND is_deleted = 0 AND visit_date = CURDATE()),
            CURDATE(),
            (SELECT MIN(visit_date) FROM open_slot
             WHERE resource_id = :rid AND is_deleted = 0 AND visit_date >= CURDATE())
        )
    """), {"rid": rid}).scalar()

    if target is None:
        target = db.execute(text("""
            SELECT MAX(visit_date) FROM open_slot
            WHERE resource_id = :rid AND is_deleted = 0
        """), {"rid": rid}).scalar()

    if target is None:
        return []

    sql = text("""
        SELECT time_period, total_quota, remaining_quota, status
        FROM open_slot
        WHERE resource_id = :rid AND is_deleted = 0 AND visit_date = :d
        ORDER BY time_period
    """)
    rows = db.execute(sql, {"rid": rid, "d": target}).mappings().all()

    return [{
        "time": row["time_period"] or "",
        "status": _slot_status(row["status"], row["remaining_quota"], row["total_quota"]),
    } for row in rows]


# ----------------------------------------------------------------
# 二、写接口（演示优先：能落库就落库，落不了返回成功）
# ----------------------------------------------------------------
@router.post("/spots", summary="新增资源")
def create_spot(body: dict | None = Body(default=None), db: Session = Depends(get_db)):
    """
    新增资源。

    修复点：
    1. 原实现只把名字/类别/区域写进库，管理员在表单里填的经纬度被直接丢掉，
       刷新后点位又回到「区域质心 + 偏移」，看起来像「坐标没保存」。
       现在把 coord 写进 lng/lat，coord_source 记为「管理员校准」。
    2. 原实现返回 {"ok": true}，前端拿不到真正的 resource_id，只能本地造一个
       `s+时间戳` 当 id，于是 hydrate 之后这个 id 对不上任何资源，新资源永远没有可约时段。
       现在返回 {"ok": true, "id": "<resource_id>"}（只增字段，不改既有 ok 语义）。
    3. 新资源同步生成未来 7 天 × 3 个时段的开放档期，保证「新增即可预约」。
    """
    try:
        b = body or {}
        name = (b.get("name") or "").strip()
        if not name:
            return {"ok": False, "error": "缺少资源名称"}

        category_id = CATEGORY_REVERSE.get(b.get("category"), 2)
        region_id = DISTRICT_REVERSE.get(b.get("district"), 2)

        # 唯一键 (resource_name, region_id) 可能冲突，先查
        exist = db.execute(text(
            "SELECT resource_id FROM tourism_resource "
            "WHERE resource_name = :n AND region_id = :r AND is_deleted = 0"
        ), {"n": name, "r": region_id}).first()
        if exist:
            return {"ok": False, "error": "同一区域已存在同名资源"}

        coord = b.get("coord")
        lng = lat = None
        if isinstance(coord, (list, tuple)) and len(coord) >= 2:
            _lng, _lat = _f(coord[0], None), _f(coord[1], None)
            if _lng is not None and -180 <= _lng <= 180 and _lat is not None and -90 <= _lat <= 90:
                lng, lat = _lng, _lat

        db.execute(text("""
            INSERT INTO tourism_resource
                (resource_name, category_id, region_id, address, lng, lat, coord_source,
                 description, avg_score, review_count, status)
            VALUES (:n, :c, :r, :a, :lng, :lat, :src, :d, :s, 0, 1)
        """), {
            "n": name, "c": category_id, "r": region_id,
            "a": b.get("address") or "待补录",
            "lng": lng, "lat": lat,
            "src": b.get("coordSource") if lng is not None else "待补录",
            "d": b.get("intro") or "",
            "s": min(max(_f(b.get("rating"), 0.0), 0.0), 5.0),
        })
        new_id = db.execute(text(
            "SELECT resource_id FROM tourism_resource "
            "WHERE resource_name = :n AND region_id = :r AND is_deleted = 0"
        ), {"n": name, "r": region_id}).scalar()

        # 默认档期：未来 7 天，每天 3 个时段（新资源直接可预约，不用等排期）
        if new_id is not None:
            for offset in range(0, 7):
                for period, quota in (("09:00-12:00", 50), ("13:00-16:00", 50), ("16:00-18:00", 30)):
                    db.execute(text("""
                        INSERT IGNORE INTO open_slot
                            (resource_id, visit_date, time_period, total_quota, remaining_quota, status)
                        VALUES (:rid, DATE_ADD(CURDATE(), INTERVAL :off DAY), :p, :q, :q, 1)
                    """), {"rid": new_id, "off": offset, "p": period, "q": quota})

        db.commit()
        return {"ok": True, "id": str(new_id) if new_id is not None else None}
    except Exception as e:
        db.rollback()
        return {"ok": False, "error": str(e)}



@router.delete("/spots/{spot_id}", summary="删除资源（逻辑删除）")
def delete_spot(spot_id: str, db: Session = Depends(get_db)):
    try:
        rid = _parse_spot_id(spot_id)
        if rid is None:
            return {"ok": True, "note": "非数字ID，仅前端生效"}
        db.execute(text(
            "UPDATE tourism_resource SET is_deleted = 1 WHERE resource_id = :rid"
        ), {"rid": rid})
        db.commit()
        return {"ok": True}
    except Exception as e:
        db.rollback()
        return {"ok": False, "error": str(e)}


@router.put("/spots/{spot_id}/closed", summary="开闭状态切换")
def set_spot_closed(spot_id: str, body: dict | None = Body(default=None), db: Session = Depends(get_db)):
    try:
        rid = _parse_spot_id(spot_id)
        if rid is None:
            return {"ok": True, "note": "非数字ID，仅前端生效"}
        closed = bool((body or {}).get("closed"))
        # closed=true → status=0（下架）；false → status=1（正常）
        db.execute(text(
            "UPDATE tourism_resource SET status = :s WHERE resource_id = :rid"
        ), {"s": 0 if closed else 1, "rid": rid})
        db.commit()
        return {"ok": True}
    except Exception as e:
        db.rollback()
        return {"ok": False, "error": str(e)}


@router.put("/spots/{spot_id}/coord", summary="校准坐标（落库）")
def set_spot_coord(spot_id: str, body: dict | None = Body(default=None), db: Session = Depends(get_db)):
    """
    把管理员校准的经纬度写入 tourism_resource.lng/lat，
    coord_source 标记为「管理员校准」，便于和 POI 抓取的数据区分。
    """
    try:
        rid = _parse_spot_id(spot_id)
        if rid is None:
            return {"ok": True, "note": "非数字ID，仅前端生效"}

        coord = (body or {}).get("coord")
        if not (isinstance(coord, list) and len(coord) == 2):
            return {"ok": False, "error": "coord 需为 [lng, lat]"}

        lng, lat = _f(coord[0], None), _f(coord[1], None)
        if lng is None or lat is None or not (-180 <= lng <= 180) or not (-90 <= lat <= 90):
            return {"ok": False, "error": "经纬度超出合法范围"}

        db.execute(text("""
            UPDATE tourism_resource
            SET lng = :lng, lat = :lat, coord_source = '管理员校准'
            WHERE resource_id = :rid AND is_deleted = 0
        """), {"lng": lng, "lat": lat, "rid": rid})
        db.commit()
        return {"ok": True}
    except Exception as e:
        db.rollback()
        return {"ok": False, "error": str(e)}


@router.post("/tickets", summary="提交投诉工单")
def create_ticket(body: dict | None = Body(default=None), db: Session = Depends(get_db)):
    try:
        b = body or {}
        title = (b.get("title") or "").strip()
        if not title:
            return {"ok": False, "error": "缺少工单标题"}

        # 前端标题格式为「票务：xxx」，据此还原 complaint_type
        ctype = "服务"
        if "：" in title:
            ctype = title.split("：", 1)[0].strip() or "服务"

        c_no = f"CP{uuid.uuid4().hex[:16].upper()}"
        db.execute(text("""
            INSERT INTO complaint
                (complaint_no, visitor_id, resource_id, complaint_type, content, status)
            VALUES (:no, 1, NULL, :t, :c, 0)
        """), {"no": c_no, "t": ctype, "c": title})
        db.commit()
        return {"ok": True, "complaint_no": c_no}
    except Exception as e:
        db.rollback()
        return {"ok": False, "error": str(e)}


@router.put("/tickets/{ticket_id}/stage", summary="工单状态流转")
def set_ticket_stage(ticket_id: str, body: dict | None = Body(default=None), db: Session = Depends(get_db)):
    try:
        tid = _parse_spot_id(ticket_id)
        if tid is None:
            return {"ok": True, "note": "非数字ID，仅前端生效"}
        stage = (body or {}).get("stage") or "待受理"
        status = STAGE_TO_STATUS.get(stage, 0)
        db.execute(text("""
            UPDATE complaint SET status = :s,
                   handle_time = CASE WHEN :s = 2 THEN NOW() ELSE handle_time END
            WHERE complaint_id = :tid
        """), {"s": status, "tid": tid})
        db.commit()
        return {"ok": True}
    except Exception as e:
        db.rollback()
        return {"ok": False, "error": str(e)}


@router.post("/reviews", summary="提交评价")
def create_review(body: dict | None = Body(default=None), db: Session = Depends(get_db)):
    """
    review.visit_id 是 NOT NULL + UNIQUE，必须挂在一条未评价的游览记录上。
    找不到可用游览记录时，不报错、返回 ok（前端内存已生效）。
    """
    try:
        b = body or {}
        content = (b.get("content") or "").strip()
        rating = _i(b.get("rating"), 5)
        if not content:
            return {"ok": False, "error": "缺少评价内容"}
        if not (1 <= rating <= 5):
            rating = 5

        # 找一条尚未评价的游览记录
        visit = db.execute(text("""
            SELECT vr.visit_id
            FROM visit_record vr
            LEFT JOIN review rv ON rv.visit_id = vr.visit_id AND rv.is_deleted = 0
            WHERE vr.is_deleted = 0 AND rv.review_id IS NULL
            LIMIT 1
        """)).first()

        if not visit:
            return {"ok": True, "note": "无可评价的游览记录，仅前端生效"}

        db.execute(text("""
            INSERT INTO review
                (visit_id, visitor_id, resource_id, rating, content,
                 review_time, is_anonymous, status)
            SELECT vr.visit_id, vr.visitor_id, vr.resource_id, :rt, :c, NOW(), 0, 1
            FROM visit_record vr WHERE vr.visit_id = :vid
        """), {"rt": rating, "c": content, "vid": visit[0]})

        # 同步资源评分
        db.execute(text("""
            UPDATE tourism_resource tr
            SET review_count = (SELECT COUNT(*) FROM review r
                                WHERE r.resource_id = tr.resource_id
                                  AND r.is_deleted = 0 AND r.status = 1),
                avg_score = COALESCE((SELECT AVG(r.rating) FROM review r
                                      WHERE r.resource_id = tr.resource_id
                                        AND r.is_deleted = 0 AND r.status = 1), 0)
            WHERE tr.resource_id = (SELECT resource_id FROM visit_record WHERE visit_id = :vid)
        """), {"vid": visit[0]})
        db.commit()
        return {"ok": True}
    except Exception as e:
        db.rollback()
        return {"ok": False, "error": str(e)}


@router.put("/reviews/{review_id}/hidden", summary="屏蔽/恢复评价")
def set_review_hidden(review_id: str, body: dict | None = Body(default=None), db: Session = Depends(get_db)):
    try:
        rid = _parse_spot_id(review_id)
        if rid is None:
            return {"ok": True, "note": "非数字ID，仅前端生效"}
        hidden = bool((body or {}).get("hidden"))
        db.execute(text(
            "UPDATE review SET status = :s WHERE review_id = :rid"
        ), {"s": 0 if hidden else 1, "rid": rid})
        db.commit()
        return {"ok": True}
    except Exception as e:
        db.rollback()
        return {"ok": False, "error": str(e)}


@router.delete("/reviews/{review_id}", summary="删除评价（逻辑删除）")
def delete_review(review_id: str, db: Session = Depends(get_db)):
    try:
        rid = _parse_spot_id(review_id)
        if rid is None:
            return {"ok": True, "note": "非数字ID，仅前端生效"}
        db.execute(text(
            "UPDATE review SET is_deleted = 1 WHERE review_id = :rid"
        ), {"rid": rid})
        db.commit()
        return {"ok": True}
    except Exception as e:
        db.rollback()
        return {"ok": False, "error": str(e)}


def _set_setting(db: Session, key: str, value: str):
    db.execute(text("""
        INSERT INTO sys_setting(setting_key, setting_value) VALUES (:k, :v)
        ON DUPLICATE KEY UPDATE setting_value = :v
    """), {"k": key, "v": value})


def _get_setting(db: Session, key: str, default: str | None = None):
    row = db.execute(text(
        "SELECT setting_value FROM sys_setting WHERE setting_key = :k"
    ), {"k": key}).first()
    return row[0] if row else default


@router.get("/settings", summary="读取系统设置（评价区开关 / 管理口令）")
def get_settings(db: Session = Depends(get_db)):
    """
    前端启动时拉取，实现「管理端改了、刷新后依然生效」。
    未配置时返回默认值，保证首次可用。
    """
    return {
        "reviewsOpen": _get_setting(db, "reviews_open", "1") == "1",
        "adminCode": _get_setting(db, "admin_code", "admin123"),
    }


@router.post("/notices", summary="发布公告（落库）")
def create_notice(body: dict | None = Body(default=None), db: Session = Depends(get_db)):
    try:
        b = body or {}
        title = (b.get("title") or "").strip()
        if not title:
            return {"ok": False, "error": "缺少公告标题"}

        db.execute(text("""
            INSERT INTO notice(title, body, publish_date, status)
            VALUES (:t, :b, CURDATE(), 1)
        """), {"t": title, "b": b.get("body") or ""})
        db.commit()
        return {"ok": True}
    except Exception as e:
        db.rollback()
        return {"ok": False, "error": str(e)}


@router.put("/settings/reviews-open", summary="评价区开关（落库）")
def set_reviews_open(body: dict | None = Body(default=None), db: Session = Depends(get_db)):
    try:
        open_ = bool((body or {}).get("open"))
        _set_setting(db, "reviews_open", "1" if open_ else "0")
        db.commit()
        return {"ok": True}
    except Exception as e:
        db.rollback()
        return {"ok": False, "error": str(e)}


@router.put("/admin/code", summary="管理口令（落库）")
def set_admin_code(body: dict | None = Body(default=None), db: Session = Depends(get_db)):
    try:
        code = ((body or {}).get("code") or "").strip()
        if not code:
            return {"ok": False, "error": "口令不能为空"}
        _set_setting(db, "admin_code", code)
        db.commit()
        return {"ok": True}
    except Exception as e:
        db.rollback()
        return {"ok": False, "error": str(e)}
