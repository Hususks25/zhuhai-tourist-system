"""
操作日志工具：写入sys_operation_log审计记录表
适配：sys_operation_log.user_id允许NULL；username禁止传None
数据库自动生成create_time、update_time，代码层不需要传递时间
"""
import logging
from sqlalchemy.orm import Session
from app.modules.system.model import SysOperationLog

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def add_operation_log(
        db: Session,
        user_id: int | None,
        username: str,
        operation_type: str,
        target_table: str,
        target_id: int | None,
        operation_detail: str,
        ip_address: str = "127.0.0.1",
        result: int = 1
):
    """
    :param db:数据库session
    :param user_id: sys_user主键，游客没有账号传None
    :param username: 【禁止None】登录用户填账号；游客填 "游客(visitor_id=xx)"
    :param operation_type: login / insert / update / delete
    :param target_table: 操作的数据库表名
    :param target_id: 记录主键id，登录填None
    :param operation_detail: 操作文字描述
    :param ip_address: 客户端ip
    :param result: 1成功，0失败
    """
    # 表结构约束：username VARCHAR(50) / operation_detail VARCHAR(500) / ip_address VARCHAR(45)。
    # 昵称较长时会因超长抛 DataError，进而把整笔业务事务回滚（预约/评价凭空失败）。
    # 审计是旁路记录，宁可截断也不能阻断主流程。
    log_obj = SysOperationLog(
        user_id=user_id,
        username=(username or "未知操作人")[:50],
        operation_type=operation_type,
        target_table=target_table,
        target_id=target_id,
        operation_detail=(operation_detail or "")[:500],
        ip_address=(ip_address or "")[:45] or "127.0.0.1",
        result=result
        # ❗ create_time、update_time 全部交给 MySQL server_default 自动生成
    )
    db.add(log_obj)
