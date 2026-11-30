from sqlalchemy import Column, VARCHAR, DATE, DATETIME, ForeignKey, Text
from sqlalchemy.dialects.mysql import TINYINT, BIGINT, INTEGER
from app.common.db import Base

class Reservation(Base):
    __tablename__ = "reservation"
    reservation_id = Column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    reservation_no = Column(VARCHAR(32), nullable=False, unique=True)
    visitor_id = Column(BIGINT(unsigned=True), ForeignKey("visitor.visitor_id"), nullable=False)
    resource_id = Column(BIGINT(unsigned=True), ForeignKey("tourism_resource.resource_id"), nullable=False)
    slot_id = Column(BIGINT(unsigned=True), ForeignKey("open_slot.slot_id"), nullable=False)
    visit_date = Column(DATE, nullable=False)
    visitor_count = Column(INTEGER, nullable=False, default=1)
    status = Column(TINYINT, nullable=False, default=0)
    reserve_time = Column(DATETIME)
    cancel_time = Column(DATETIME, nullable=True)
    create_time = Column(DATETIME, nullable=False)
    update_time = Column(DATETIME, nullable=False)
    is_deleted = Column(TINYINT, default=0, nullable=False)

class VerificationRecord(Base):
    __tablename__ = "verification_record"
    verify_id = Column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    reservation_id = Column(BIGINT(unsigned=True), ForeignKey("reservation.reservation_id"), nullable=False, unique=True)
    verify_time = Column(DATETIME)
    operator_id = Column(BIGINT(unsigned=True), ForeignKey("sys_user.user_id"), nullable=False)
    verify_remark = Column(VARCHAR(200), nullable=True)
    create_time = Column(DATETIME, nullable=False)
    update_time = Column(DATETIME, nullable=False)
    is_deleted = Column(TINYINT, default=0, nullable=False)

class VisitRecord(Base):
    __tablename__ = "visit_record"
    visit_id = Column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    reservation_id = Column(BIGINT(unsigned=True), ForeignKey("reservation.reservation_id"), nullable=False, unique=True)
    visitor_id = Column(BIGINT(unsigned=True), ForeignKey("visitor.visitor_id"), nullable=False)
    resource_id = Column(BIGINT(unsigned=True), ForeignKey("tourism_resource.resource_id"), nullable=False)
    visit_date = Column(DATE, nullable=False)
    is_reviewed = Column(TINYINT, default=0)
    create_time = Column(DATETIME, nullable=False)
    update_time = Column(DATETIME, nullable=False)
    is_deleted = Column(TINYINT, default=0, nullable=False)
