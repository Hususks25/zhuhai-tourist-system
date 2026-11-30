from fastapi import APIRouter, Depends
from fastapi.encoders import jsonable_encoder
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.common.db import get_db
from app.common.response import resp_success
from app.modules.base.model import Region, ResourceCategory

router = APIRouter(prefix="/api/base", tags=["基础字典模块"])

@router.get("/region/list")
def get_region_list(db:Session=Depends(get_db)):
    """获取行政区域列表"""
    data = db.query(Region).filter(Region.is_deleted==0).all()
    return resp_success(data=jsonable_encoder(data))

@router.get("/category/list")
def get_category_list(db:Session=Depends(get_db)):
    """获取资源类别列表"""
    data = db.query(ResourceCategory).filter(ResourceCategory.is_deleted==0).all()
    return resp_success(data=jsonable_encoder(data))

@router.get("/visitor/list")
def get_visitor_list(db:Session=Depends(get_db)):
    """
    游客列表。

    修复点：原先直接查 visitor 基表，把 phone（明文手机号）一并吐给调用方，
    而 03_create_views.sql 里早就备好了只含公开字段的 v_visitor_public 视图，
    接口层却没用它 —— 「视图隐藏敏感字段」在接口这一层是失效的。
    这里改为走视图，字段集合与视图一致（visitor_id / nickname / gender / register_time）。
    """
    rows = db.execute(text("""
        SELECT visitor_id, nickname, gender, register_time
        FROM v_visitor_public
        ORDER BY visitor_id
    """)).mappings().all()
    # register_time 是 datetime，JSONResponse 直接 dumps 会抛 TypeError → 500，
    # 这里显式转字符串（与 /api/spots 的时间格式化口径一致）
    return resp_success(data=[{
        "visitor_id": r["visitor_id"],
        "nickname": r["nickname"],
        "gender": r["gender"],
        "register_time": r["register_time"].strftime("%Y-%m-%d %H:%M:%S") if r["register_time"] else None,
    } for r in rows])
