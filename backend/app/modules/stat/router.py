"""
app/modules/stat/router.py
统计分析模块接口，修复MySQL JOIN别名语法、date/decimal JSON序列化问题
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.common.db import get_db
from app.common.response import resp_success
import decimal
from datetime import date

def convert_row(row):
    """把sqlalchemy行对象里面的 date、decimal 转为python原生类型，解决json序列化报错"""
    d = dict(row)
    for k, v in d.items():
        if isinstance(v, decimal.Decimal):
            d[k] = float(v)
        elif isinstance(v, date):
            d[k] = v.isoformat()
    return d

router = APIRouter(prefix="/api/stat", tags=["数据统计分析模块"])


@router.get("/region_visitor")
def stat_region_visitor(db: Session = Depends(get_db)):
    """各区域客流量统计：统计每个区域游览记录数量"""
    # 修复：不要在ON子句中使用表别名vv，改写JOIN顺序
    sql = text("""
        SELECT r.region_id,r.region_name,COUNT(vv.visit_id) AS visitor_count
        FROM region r
        LEFT JOIN tourism_resource tr 
            ON tr.region_id=r.region_id AND tr.is_deleted=0
        LEFT JOIN visit_record vv 
            ON tr.resource_id = vv.resource_id AND vv.is_deleted=0
        WHERE r.is_deleted=0 AND r.region_level=2
        GROUP BY r.region_id,r.region_name
        ORDER BY visitor_count DESC;
    """)
    rows = db.execute(sql).mappings().all()
    data = [convert_row(r) for r in rows]
    return resp_success(data=data)


@router.get("/hot_resource_top")
def stat_hot_resource_top(
        top_n: int = Query(default=5, ge=1, le=50, description="返回TOP‑N景点数量"),
        db: Session = Depends(get_db)
):
    """热门景点TOP N，按游览访问量排序"""
    sql = text("""
        SELECT tr.resource_id, tr.resource_name, COUNT(v.visit_id) AS visit_cnt
        FROM tourism_resource tr
        LEFT JOIN visit_record v ON tr.resource_id = v.resource_id AND v.is_deleted=0
        WHERE tr.is_deleted=0
        GROUP BY tr.resource_id, tr.resource_name
        ORDER BY visit_cnt DESC LIMIT :tn;
    """)
    rows = db.execute(sql, {"tn": top_n}).mappings().all()
    data = [convert_row(r) for r in rows]
    return resp_success(data=data)


@router.get("/reserve_trend")
def stat_reserve_trend(db: Session = Depends(get_db)):
    """预约量按日期趋势统计"""
    sql = text("""
        SELECT DATE(reserve_time) AS stat_date, COUNT(reservation_id) AS reserve_cnt, status
        FROM reservation
        WHERE is_deleted = 0
        GROUP BY DATE(reserve_time), status
        ORDER BY stat_date ASC;
    """)
    rows = db.execute(sql).mappings().all()
    data = [convert_row(r) for r in rows]
    return resp_success(data=data)


@router.get("/score_satisfaction")
def stat_score_satisfaction(db: Session = Depends(get_db)):
    """资源评分满意度统计，按分数段统计评价数量"""
    sql = text("SELECT * FROM v_stat_satisfaction;")
    rows = db.execute(sql).mappings().all()
    data = [convert_row(r) for r in rows]
    return resp_success(data=data)


@router.get("/satisfaction_overview")
def stat_satisfaction_overview(db: Session = Depends(get_db)):
    """全平台满意度总览"""
    sql = text("SELECT * FROM v_stat_satisfaction_overview;")
    row = db.execute(sql).mappings().fetchone()
    if row is None:
        return resp_success(data=None)
    data = convert_row(row)
    return resp_success(data=data)
