from sqlalchemy import Column, VARCHAR, DATETIME, ForeignKey, Text
from sqlalchemy.dialects.mysql import TINYINT, BIGINT, INTEGER
from app.common.db import Base

class SysRolePermission(Base):
    __tablename__ = "sys_role_permission"
    role_id = Column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    role_code = Column(VARCHAR(30), nullable=False, unique=True)
    role_name = Column(VARCHAR(50), nullable=False, unique=True)
    menu_permission = Column(VARCHAR(500), nullable=False)
    api_permission = Column(VARCHAR(500), nullable=False)
    data_scope = Column(TINYINT, nullable=False)
    security_level = Column(TINYINT, nullable=False)
    status = Column(TINYINT, nullable=False)
    create_time = Column(DATETIME, nullable=False, server_default="CURRENT_TIMESTAMP")
    update_time = Column(DATETIME, nullable=False, server_default="CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP")
    is_deleted = Column(TINYINT, default=0, nullable=False)

class SysUser(Base):
    __tablename__ = "sys_user"
    user_id = Column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    username = Column(VARCHAR(50), nullable=False, unique=True)
    password_hash = Column(VARCHAR(255), nullable=False)
    password_salt = Column(VARCHAR(32), nullable=False)
    real_name = Column(VARCHAR(50), nullable=False)
    phone_enc = Column(VARCHAR(128), nullable=True)
    id_card_enc = Column(VARCHAR(128), nullable=True)
    user_type = Column(TINYINT, nullable=False)
    role_id = Column(BIGINT(unsigned=True), ForeignKey("sys_role_permission.role_id"), nullable=False)
    status = Column(TINYINT, nullable=False)
    pwd_update_time = Column(DATETIME, nullable=False, server_default="CURRENT_TIMESTAMP")
    last_login_time = Column(DATETIME, nullable=True)
    login_fail_count = Column(INTEGER, nullable=False)
    create_time = Column(DATETIME, nullable=False, server_default="CURRENT_TIMESTAMP")
    update_time = Column(DATETIME, nullable=False, server_default="CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP")
    is_deleted = Column(TINYINT, default=0, nullable=False)

class SysOperationLog(Base):
    __tablename__ = "sys_operation_log"
    log_id = Column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    user_id = Column(BIGINT(unsigned=True), ForeignKey("sys_user.user_id"), nullable=True)
    username = Column(VARCHAR(50), nullable=False)
    operation_type = Column(VARCHAR(30), nullable=False)
    target_table = Column(VARCHAR(50), nullable=False)
    target_id = Column(BIGINT(unsigned=True), nullable=True)
    operation_detail = Column(VARCHAR(500), nullable=False)
    ip_address = Column(VARCHAR(45), nullable=False)
    result = Column(TINYINT, nullable=False, default=1)
    # 重点：加上 server_default，告诉SQLAlchemy时间由数据库生成，ORM不要传None
    create_time = Column(DATETIME, nullable=False, server_default="CURRENT_TIMESTAMP")
    update_time = Column(DATETIME, nullable=False, server_default="CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP")
    is_deleted = Column(TINYINT, default=0, nullable=False)
