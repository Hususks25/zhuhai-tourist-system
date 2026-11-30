from sqlalchemy import Column, VARCHAR, CHAR, DATETIME, ForeignKey, Text
from sqlalchemy.dialects.mysql import TINYINT, BIGINT, INTEGER
from app.common.db import Base
from sqlalchemy.orm import relationship

class Region(Base):
    __tablename__ = "region"
    region_id = Column(BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="区域ID")
    region_name = Column(VARCHAR(50), nullable=False, comment="区域名称")
    parent_id = Column(BIGINT(unsigned=True), ForeignKey("region.region_id"), nullable=True, comment="父级区域ID")
    region_level = Column(TINYINT, nullable=False, comment="区域级别")
    sort = Column(INTEGER, default=0, comment="排序号")
    create_time = Column(DATETIME, nullable=False, comment="创建时间")
    update_time = Column(DATETIME, nullable=False, comment="更新时间")
    is_deleted = Column(TINYINT, default=0, nullable=False, comment="逻辑删除")

class ResourceCategory(Base):
    __tablename__ = "resource_category"
    category_id = Column(BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="类别ID")
    category_name = Column(VARCHAR(50), nullable=False, unique=True, comment="类别名称")
    category_desc = Column(VARCHAR(200), nullable=True, comment="类别描述")
    sort = Column(INTEGER, default=0, comment="排序号")
    create_time = Column(DATETIME, nullable=False)
    update_time = Column(DATETIME, nullable=False)
    is_deleted = Column(TINYINT, default=0, nullable=False)

class Visitor(Base):
    __tablename__ = "visitor"
    visitor_id = Column(BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="游客ID")
    user_id = Column(BIGINT(unsigned=True), ForeignKey("sys_user.user_id"), nullable=False, unique=True, comment="关联账号ID")
    nickname = Column(VARCHAR(50), nullable=False, comment="昵称")
    gender = Column(CHAR(2), default="男", comment="性别")
    phone = Column(CHAR(11), nullable=False, unique=True, comment="手机号")
    avatar = Column(VARCHAR(255), nullable=True, comment="头像")
    register_time = Column(DATETIME, comment="注册时间")
    create_time = Column(DATETIME, nullable=False)
    update_time = Column(DATETIME, nullable=False)
    is_deleted = Column(TINYINT, default=0, nullable=False)
