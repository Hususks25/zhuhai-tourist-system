from sqlalchemy import Column, VARCHAR, DECIMAL, DATE, DATETIME, ForeignKey, Text
from sqlalchemy.dialects.mysql import TINYINT, BIGINT, INTEGER
from app.common.db import Base

class TourismResource(Base):
    __tablename__ = "tourism_resource"
    resource_id = Column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    resource_name = Column(VARCHAR(100), nullable=False)
    category_id = Column(BIGINT(unsigned=True), ForeignKey("resource_category.category_id"), nullable=False)
    region_id = Column(BIGINT(unsigned=True), ForeignKey("region.region_id"), nullable=False)
    address = Column(VARCHAR(200), nullable=False)
    # 07_member2_alter.sql 增补的坐标字段：前端地图打点直接依赖
    lng = Column(DECIMAL(10, 6), nullable=True)
    lat = Column(DECIMAL(10, 6), nullable=True)
    coord_source = Column(VARCHAR(20), nullable=True)
    description = Column(Text, nullable=True)
    cover_image = Column(VARCHAR(255), nullable=True)
    avg_score = Column(DECIMAL(2,1), default=0.0)
    review_count = Column(INTEGER, default=0)
    # 07_member2_alter.sql 增补：0下架 1正常开放 2维护中
    status = Column(TINYINT, nullable=False, default=1)
    contact_phone = Column(VARCHAR(20), nullable=True)
    opening_hours = Column(VARCHAR(100), nullable=True)
    ticket_price = Column(DECIMAL(10,2), default=0.00)
    merchant_id = Column(BIGINT(unsigned=True), ForeignKey("sys_user.user_id"), nullable=True)
    create_time = Column(DATETIME, nullable=False)
    update_time = Column(DATETIME, nullable=False)
    is_deleted = Column(TINYINT, default=0, nullable=False)

class OpenSlot(Base):
    __tablename__ = "open_slot"
    slot_id = Column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    resource_id = Column(BIGINT(unsigned=True), ForeignKey("tourism_resource.resource_id"), nullable=False)
    visit_date = Column(DATE, nullable=False)
    time_period = Column(VARCHAR(30), nullable=False)
    total_quota = Column(INTEGER, nullable=False)
    remaining_quota = Column(INTEGER, nullable=False)
    # 07_member2_alter.sql 增补：0关闭 1开放
    status = Column(TINYINT, nullable=False, default=1)
    create_time = Column(DATETIME, nullable=False)
    update_time = Column(DATETIME, nullable=False)
    is_deleted = Column(TINYINT, default=0, nullable=False)

class TourismActivity(Base):
    __tablename__ = "tourism_activity"
    activity_id = Column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    activity_name = Column(VARCHAR(100), nullable=False)
    resource_id = Column(BIGINT(unsigned=True), ForeignKey("tourism_resource.resource_id"), nullable=True)
    activity_type = Column(VARCHAR(30), nullable=False)
    start_time = Column(DATETIME, nullable=False)
    end_time = Column(DATETIME, nullable=False)
    activity_desc = Column(Text, nullable=True)
    total_quota = Column(INTEGER, default=0)
    remaining_quota = Column(INTEGER, default=0)
    organizer = Column(VARCHAR(100), nullable=True)
    create_time = Column(DATETIME, nullable=False)
    update_time = Column(DATETIME, nullable=False)
    is_deleted = Column(TINYINT, default=0, nullable=False)
