from fastapi import APIRouter, Depends
from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session
from sqlalchemy import text
from datetime import datetime
from app.common.db import ensure_transaction, get_db
from app.common.response import resp_success, resp_fail
from app.common.logger import add_operation_log
from app.modules.review.model import Review,ReviewImage,ReviewReply,Complaint
from app.modules.reservation.model import VisitRecord

router = APIRouter(prefix="/api/review", tags=["评价投诉模块"])

@router.get("/list")
def review_list(db:Session=Depends(get_db)):
    res = db.query(Review).filter(Review.is_deleted==0).all()
    return resp_success(data=jsonable_encoder(res))

@router.get("/complaint/list")
def complaint_list(db:Session=Depends(get_db)):
    res = db.query(Complaint).filter(Complaint.is_deleted==0).all()
    return resp_success(data=jsonable_encoder(res))


@router.post("/submit")
def submit_review(visit_id:int,rating:int,content:str,visitor_id:int,db:Session=Depends(get_db)):
    """提交评价：必须有未评价的游览记录，评价后标记is_reviewed=1，自动更新资源平均分、评价数量"""
    try:
        ensure_transaction(db)
        visit = db.query(VisitRecord).filter(VisitRecord.visit_id==visit_id,VisitRecord.is_deleted==0).with_for_update().first()
        if not visit:
            db.rollback()
            return resp_fail(message="游览记录不存在，不能提交评价")
        if visit.is_reviewed == 1:
            db.rollback()
            return resp_fail(message="该游览记录已经完成评价，不允许重复评价")
        if not (1 <= rating <=5):
            db.rollback()
            return resp_fail(message="评分必须是1‑5之间的整数")
        now = datetime.now()
        new_review = Review(
            visit_id=visit_id,
            visitor_id=visitor_id,
            resource_id=visit.resource_id,
            rating=rating,
            content=content,
            review_time=now,
            is_anonymous=0,
            status=1,
            create_time=now,
            update_time=now,
            is_deleted=0
        )
        db.add(new_review)
        db.flush()
        rev_id = new_review.review_id
        visit.is_reviewed = 1
        visit.update_time = now
        db.execute(text("""
UPDATE tourism_resource tr
SET review_count = review_count + 1,
avg_score = (SELECT AVG(rating) FROM review r WHERE r.resource_id=tr.resource_id AND r.is_deleted=0 AND r.status=1)
WHERE tr.resource_id=:rid
"""),{"rid":visit.resource_id})

        # ✅日志放commit之前；游客场景username不能传None
        add_operation_log(
            db,
            user_id=None,
            username=f"游客(visitor_id={visitor_id})",
            operation_type="insert",
            target_table="review",
            target_id=rev_id,
            operation_detail=f"visit_id={visit_id}提交游客评价"
        )
        db.commit()
        return resp_success(message="评价提交成功")
    except Exception as e:
        db.rollback()
        return resp_fail(message=f"提交评价异常:{str(e)}")


@router.post("/reply")
def submit_review_reply(review_id:int,replier_id:int,content:str,db:Session=Depends(get_db)):
    """管理员/商户回复评价"""
    try:
        ensure_transaction(db)
        rev = db.query(Review).filter(Review.review_id==review_id,Review.is_deleted==0).first()
        if not rev:
            db.rollback()
            return resp_fail(message="评价记录不存在")
        now = datetime.now()
        rp = ReviewReply(
            review_id=review_id,
            replier_id=replier_id,
            content=content,
            reply_time=now,
            create_time=now,
            update_time=now,
            is_deleted=0
        )
        db.add(rp)
        db.flush()
        reply_id = rp.reply_id

        add_operation_log(
            db,
            user_id=replier_id,
            username=f"工作人员(replier_id={replier_id})",
            operation_type="insert",
            target_table="review_reply",
            target_id=reply_id,
            operation_detail=f"回复评价review_id={review_id}"
        )
        db.commit()
        return resp_success(message="回复成功")
    except Exception as e:
        db.rollback()
        return resp_fail(message=f"回复异常:{str(e)}")


@router.post("/complaint/submit")
def submit_complaint(visitor_id:int,complaint_type:str,content:str,resource_id:int|None=None,db:Session=Depends(get_db)):
    """
    游客提交投诉。

    参数修正（2026-11-30）：
    原签名 `resource_id: int|None` 没有默认值，FastAPI 会把它当**必填**查询参数，
    于是「不指定景点」的投诉（该字段本就允许为空）直接 422，接口等于不可用。
    现在 resource_id 缺省为 None，其余参数保持必填。
    """
    import uuid
    try:
        ensure_transaction(db)
        now = datetime.now()
        c_no = f"CP{uuid.uuid4().hex[:16].upper()}"
        cmp = Complaint(
            complaint_no=c_no,
            visitor_id=visitor_id,
            resource_id=resource_id,
            complaint_type=complaint_type,
            content=content,
            status=0,
            create_time=now,
            update_time=now,
            is_deleted=0
        )
        db.add(cmp)
        db.flush()
        cid = cmp.complaint_id

        add_operation_log(
            db,
            user_id=None,
            username=f"游客(visitor_id={visitor_id})",
            operation_type="insert",
            target_table="complaint",
            target_id=cid,
            operation_detail=f"提交投诉，投诉编号{c_no}"
        )
        db.commit()
        return resp_success(message="投诉提交成功",data={"complaint_no":c_no})
    except Exception as e:
        db.rollback()
        return resp_fail(message=f"提交投诉异常:{str(e)}")


@router.post("/complaint/handle")
def handle_complaint(complaint_id:int,handler_id:int,handle_result:str,db:Session=Depends(get_db)):
    """管理员处理投诉，填写处理结果"""
    try:
        ensure_transaction(db)
        cmp = db.query(Complaint).filter(Complaint.complaint_id==complaint_id,Complaint.is_deleted==0).with_for_update().first()
        if not cmp:
            db.rollback()
            return resp_fail(message="投诉记录不存在")
        if cmp.status >=2:
            db.rollback()
            return resp_fail(message="该投诉已经处理完毕，不能重复处理")
        now = datetime.now()
        cmp.status =2
        cmp.handler_id = handler_id
        cmp.handle_result = handle_result
        cmp.handle_time = now
        cmp.update_time = now

        add_operation_log(
            db,
            user_id=handler_id,
            username=f"工作人员(handler_id={handler_id})",
            operation_type="update",
            target_table="complaint",
            target_id=complaint_id,
            operation_detail=f"处理投诉complaint_id:{complaint_id}"
        )
        db.commit()
        return resp_success(message="投诉处理完成")
    except Exception as e:
        db.rollback()
        return resp_fail(message=f"处理投诉异常:{str(e)}")
