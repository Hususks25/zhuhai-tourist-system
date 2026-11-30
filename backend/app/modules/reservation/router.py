from fastapi import APIRouter, Depends
from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.common.db import ensure_transaction, get_db
from app.common.response import resp_success, resp_fail
from app.common.logger import add_operation_log
from app.modules.reservation.model import Reservation,VerificationRecord,VisitRecord
from app.modules.base.model import Visitor
import uuid
from datetime import datetime

router = APIRouter(prefix="/api/reservation", tags=["预约游览模块"])

@router.get("/list")
def reservation_list(db:Session=Depends(get_db)):
    res = db.query(Reservation).filter(Reservation.is_deleted==0).all()
    return resp_success(data=jsonable_encoder(res))


@router.post("/create")
def create_reservation(visitor_id:int,slot_id:int,visitor_count:int,db:Session=Depends(get_db)):
    """预约下单，事务+行锁FOR UPDATE，防超卖（课程重点）"""
    try:
        if visitor_count is None or visitor_count < 1:
            return resp_fail(message="预约人数至少为 1 人")
        ensure_transaction(db)
        visitor = db.query(Visitor).filter(Visitor.visitor_id == visitor_id).with_for_update().first()
        if not visitor:
            db.rollback()
            return resp_fail(message="游客信息不存在")

        exist_res = db.query(Reservation).filter(
            Reservation.visitor_id == visitor_id,
            Reservation.slot_id == slot_id,
            Reservation.is_deleted ==0,
            Reservation.status.in_([0,1])
        ).first()
        if exist_res:
            db.rollback()
            return resp_fail(message="该游客已经预约过该时段，不可重复预约")

        slot = db.execute(text("SELECT * FROM open_slot WHERE slot_id=:sid FOR UPDATE"),{"sid":slot_id}).fetchone()
        if not slot:
            db.rollback()
            return resp_fail(message="开放时段不存在")
        # 时段关闭（status=0）时不应再放出名额，原先漏了这道判断
        if int(getattr(slot, "status", 1) or 0) != 1:
            db.rollback()
            return resp_fail(message="该时段已关闭，暂不可预约")
        if slot.remaining_quota < visitor_count:
            db.rollback()
            return resp_fail(message="剩余名额不足，预约失败")

        db.execute(text("UPDATE open_slot SET remaining_quota=remaining_quota-:cnt WHERE slot_id=:sid"),{"cnt":visitor_count,"sid":slot_id})
        new_no = f"RS{uuid.uuid4().hex[:16].upper()}"
        now = datetime.now()
        new_res = Reservation(
            reservation_no=new_no,
            visitor_id=visitor_id,
            resource_id=slot.resource_id,
            slot_id=slot_id,
            visit_date=slot.visit_date,
            visitor_count=visitor_count,
            status=0,
            reserve_time=now,
            create_time=now,
            update_time=now,
            is_deleted=0
        )
        db.add(new_res)
        db.flush()
        rid = new_res.reservation_id

        # ✅日志放在commit()之前，同一事务！！！
        add_operation_log(
            db,
            user_id=None,
            username=f"游客[{visitor.nickname}](visitor_id={visitor_id})",
            operation_type="insert",
            target_table="reservation",
            target_id=rid,
            operation_detail=f"预约下单，预约单号：{new_no},slot_id={slot_id}"
        )
        db.commit()
        return resp_success(message="预约成功",data={"reservation_no":new_no})
    except Exception as e:
        db.rollback()
        return resp_fail(message=f"预约异常:{str(e)}")


@router.post("/verify")
def verify_reservation(reservation_id:int,operator_id:int,db:Session=Depends(get_db)):
    """预约核销 operator_id 是sys_user.user_id工作人员账号"""
    try:
        ensure_transaction(db)
        resv = db.query(Reservation).filter(Reservation.reservation_id==reservation_id,Reservation.is_deleted==0).with_for_update().first()
        if not resv:
            db.rollback()
            return resp_fail(message="预约记录不存在")
        if resv.status != 0:
            db.rollback()
            return resp_fail(message="该预约不可核销")
        now = datetime.now()
        vr = VerificationRecord(
            reservation_id=reservation_id,
            operator_id=operator_id,
            verify_time=now,
            create_time=now,
            update_time=now,
            is_deleted=0
        )
        db.add(vr)
        resv.status =1
        resv.update_time = now
        visit_rec = VisitRecord(
            reservation_id=reservation_id,
            visitor_id=resv.visitor_id,
            resource_id=resv.resource_id,
            visit_date=resv.visit_date,
            is_reviewed=0,
            create_time=now,
            update_time=now,
            is_deleted=0
        )
        db.add(visit_rec)

        # ✅日志放在commit()之前，同一事务！！！
        add_operation_log(
            db,
            user_id=operator_id,
            username=f"工作人员(operator_id={operator_id})",
            operation_type="update",
            target_table="reservation",
            target_id=reservation_id,
            operation_detail=f"核销预约reservation_id:{reservation_id}"
        )
        db.commit()
        return resp_success(message="核销完成")
    except Exception as e:
        db.rollback()
        return resp_fail(message=f"核销失败:{str(e)}")


@router.post("/cancel")
def cancel_reservation(reservation_id:int,db:Session=Depends(get_db)):
    """取消预约：归还名额，预约状态置2(已取消)"""
    try:
        ensure_transaction(db)
        resv = db.query(Reservation).filter(Reservation.reservation_id==reservation_id,Reservation.is_deleted==0).with_for_update().first()
        if not resv:
            db.rollback()
            return resp_fail(message="预约记录不存在")
        if resv.status !=0:
            db.rollback()
            return resp_fail(message="只有待核销状态预约才允许取消")

        db.execute(text("UPDATE open_slot SET remaining_quota=remaining_quota+:cnt WHERE slot_id=:sid"),
                   {"cnt":resv.visitor_count,"sid":resv.slot_id})
        now = datetime.now()
        resv.status = 2
        resv.cancel_time = now
        resv.update_time = now

        # ✅日志放在commit()之前，同一事务！！！
        add_operation_log(
            db,
            user_id=None,
            username=f"游客(visitor_id={resv.visitor_id})",
            operation_type="update",
            target_table="reservation",
            target_id=reservation_id,
            operation_detail=f"取消预约reservation_id:{reservation_id}"
        )
        db.commit()
        return resp_success(message="预约已取消")
    except Exception as e:
        db.rollback()
        return resp_fail(message=f"取消预约异常:{str(e)}")
