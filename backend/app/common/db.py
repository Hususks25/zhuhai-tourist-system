"""
数据库连接封装
zhuhai‑tourism‑system / backend/app/common/db.py
"""
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import Session, sessionmaker
from app.config.settings import settings

# 创建数据库引擎
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    echo=False
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# 获取数据库会话依赖
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def ensure_transaction(db: Session) -> None:
    """
    开启事务，但容忍「会话里已经有事务」的情况。

    直接把 db.begin() 写在业务函数开头是脆的：只要在任何一句 SQL 之后调用，
    SQLAlchemy 2.x 会抛 InvalidRequestError: a transaction is already begun on this Session，
    接口就变成 500。统一用这个函数，重复调用不会报错。
    """
    if not db.in_transaction():
        db.begin()
