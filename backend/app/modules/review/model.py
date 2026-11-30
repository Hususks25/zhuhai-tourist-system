from sqlalchemy import Column, VARCHAR, DATETIME, ForeignKey, Text
from sqlalchemy.dialects.mysql import TINYINT, BIGINT, INTEGER
from app.common.db import Base

class Review(Base):
    __tablename__ = "review"
    review_id = Column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    visit_id = Column(BIGINT(unsigned=True), ForeignKey("visit_record.visit_id"), nullable=False, unique=True)
    visitor_id = Column(BIGINT(unsigned=True), ForeignKey("visitor.visitor_id"), nullable=False)
    resource_id = Column(BIGINT(unsigned=True), ForeignKey("tourism_resource.resource_id"), nullable=False)
    rating = Column(TINYINT, nullable=False)
    content = Column(Text, nullable=True)
    # 07_member2_alter.sql 增补：前端评价卡片展示点赞数
    like_count = Column(INTEGER, nullable=False, default=0)
    review_time = Column(DATETIME)
    is_anonymous = Column(TINYINT, default=0)
    status = Column(TINYINT, default=1)
    create_time = Column(DATETIME, nullable=False)
    update_time = Column(DATETIME, nullable=False)
    is_deleted = Column(TINYINT, default=0, nullable=False)

class ReviewImage(Base):
    __tablename__ = "review_image"
    image_id = Column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    review_id = Column(BIGINT(unsigned=True), ForeignKey("review.review_id"), nullable=False)
    image_url = Column(VARCHAR(255), nullable=False)
    sort = Column(INTEGER, default=0)
    create_time = Column(DATETIME, nullable=False)
    update_time = Column(DATETIME, nullable=False)
    is_deleted = Column(TINYINT, default=0, nullable=False)

class ReviewReply(Base):
    __tablename__ = "review_reply"
    reply_id = Column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    review_id = Column(BIGINT(unsigned=True), ForeignKey("review.review_id"), nullable=False)
    replier_id = Column(BIGINT(unsigned=True), ForeignKey("sys_user.user_id"), nullable=False)
    content = Column(Text, nullable=False)
    reply_time = Column(DATETIME)
    create_time = Column(DATETIME, nullable=False)
    update_time = Column(DATETIME, nullable=False)
    is_deleted = Column(TINYINT, default=0, nullable=False)

class Complaint(Base):
    __tablename__ = "complaint"
    complaint_id = Column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    complaint_no = Column(VARCHAR(32), nullable=False, unique=True)
    visitor_id = Column(BIGINT(unsigned=True), ForeignKey("visitor.visitor_id"), nullable=False)
    resource_id = Column(BIGINT(unsigned=True), ForeignKey("tourism_resource.resource_id"), nullable=True)
    complaint_type = Column(VARCHAR(30), nullable=False)
    content = Column(Text, nullable=False)
    status = Column(TINYINT, default=0)
    handler_id = Column(BIGINT(unsigned=True), ForeignKey("sys_user.user_id"), nullable=True)
    handle_result = Column(Text, nullable=True)
    handle_time = Column(DATETIME, nullable=True)
    create_time = Column(DATETIME, nullable=False)
    update_time = Column(DATETIME, nullable=False)
    is_deleted = Column(TINYINT, default=0, nullable=False)
