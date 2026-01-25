from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from app.core.config import settings

# 示例：创建数据库引擎（根据实际使用的数据库调整）
# 如果没有配置DATABASE_URL，使用SQLite内存数据库作为示例
if settings.DATABASE_URL:
    engine = create_engine(settings.DATABASE_URL)
else:
    # 使用SQLite内存数据库作为示例
    engine = create_engine("sqlite:///./test.db", connect_args={"check_same_thread": False})

# 创建会话工厂
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 创建基类
Base = declarative_base()

# 依赖注入：获取数据库会话
def get_db():
    """获取数据库会话的依赖"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
