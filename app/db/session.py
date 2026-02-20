from sqlalchemy import create_engine, event
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

def get_database_url() -> str:
    if settings.DATABASE_URL:
        return settings.DATABASE_URL
    return "sqlite:///./test.db"

def get_engine_args() -> dict:
    args = {
        "pool_pre_ping": True,
        "echo": settings.DEBUG,
    }
    
    db_url = get_database_url()
    
    if db_url.startswith("sqlite"):
        args["connect_args"] = {"check_same_thread": False}
        args["poolclass"] = StaticPool
    else:
        args["pool_size"] = settings.DATABASE_POOL_SIZE
        args["max_overflow"] = settings.DATABASE_MAX_OVERFLOW
        args["pool_timeout"] = settings.DATABASE_POOL_TIMEOUT
        args["pool_recycle"] = settings.DATABASE_POOL_RECYCLE
    
    return args

engine = create_engine(get_database_url(), **get_engine_args())

@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    if get_database_url().startswith("sqlite"):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    except Exception as e:
        logger.error(f"Database session error: {e}")
        db.rollback()
        raise
    finally:
        db.close()

def init_db():
    from app.db.models import User, Enterprise, EnterpriseDashboard
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created successfully")

def drop_db():
    Base.metadata.drop_all(bind=engine)
    logger.info("Database tables dropped successfully")
