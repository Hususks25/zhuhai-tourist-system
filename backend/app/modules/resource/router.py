from fastapi import APIRouter, Depends, Query
from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session
from sqlalchemy import or_
from app.common.db import get_db
from app.common.response import resp_success
from app.modules.resource.model import TourismResource,OpenSlot,TourismActivity

router = APIRouter(prefix="/api/resource", tags=["文旅资源模块"])

@router.get("/list")
def resource_list(db:Session=Depends(get_db)):
    res = db.query(TourismResource).filter(TourismResource.is_deleted==0).all()
    return resp_success(data=jsonable_encoder(res))


@router.get("/search")
def resource_search(
        region_id: int | None = Query(default=None, description="按行政区域筛选"),
        category_id: int | None = Query(default=None, description="按资源类别筛选"),
        min_score: float | None = Query(default=None, ge=0, le=5, description="最低评分"),
        keyword: str | None = Query(default=None, description="关键词，匹配资源名称/地址"),
        page: int = Query(default=1, ge=1, description="页码"),
        page_size: int = Query(default=10, ge=1, le=100, description="每页条数"),
        db: Session = Depends(get_db)
):
    """
    多条件组合检索（需求规格说明书 §3.3-4）
    支持：区域 + 类别 + 最低评分 + 关键词，任意组合；结果分页。

    说明：关键词使用 LIKE '%kw%' 前后通配，无法走索引，数据量小时可接受；
    若后续数据量增大，建议改为全文索引或前缀匹配。
    """
    q = db.query(TourismResource).filter(TourismResource.is_deleted == 0)

    if region_id is not None:
        q = q.filter(TourismResource.region_id == region_id)
    if category_id is not None:
        q = q.filter(TourismResource.category_id == category_id)
    if min_score is not None:
        q = q.filter(TourismResource.avg_score >= min_score)
    if keyword:
        kw = f"%{keyword.strip()}%"
        q = q.filter(or_(
            TourismResource.resource_name.like(kw),
            TourismResource.address.like(kw),
        ))

    total = q.count()
    rows = (q.order_by(TourismResource.avg_score.desc(), TourismResource.resource_id.asc())
             .offset((page - 1) * page_size)
             .limit(page_size)
             .all())

    return resp_success(data={
        "total": total,
        "page": page,
        "page_size": page_size,
        "list": jsonable_encoder(rows),
    })


@router.get("/slot/list")
def slot_list(resource_id: int | None = Query(default=None, description="按资源筛选，不传则返回全部"),
              db:Session=Depends(get_db)):
    q = db.query(OpenSlot).filter(OpenSlot.is_deleted==0)
    if resource_id is not None:
        q = q.filter(OpenSlot.resource_id == resource_id)
    return resp_success(data=jsonable_encoder(q.all()))


@router.get("/activity/list")
def activity_list(resource_id: int | None = Query(default=None, description="按资源筛选，不传则返回全部"),
                  db:Session=Depends(get_db)):
    q = db.query(TourismActivity).filter(TourismActivity.is_deleted==0)
    if resource_id is not None:
        q = q.filter(TourismActivity.resource_id == resource_id)
    return resp_success(data=jsonable_encoder(q.all()))
