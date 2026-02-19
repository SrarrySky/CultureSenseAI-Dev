from pydantic_settings import BaseSettings
from typing import Optional, List
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent

class Settings(BaseSettings):
    PROJECT_NAME: str = "CultureSenseAI"
    API_V1_STR: str = "/api/v1"
    DEBUG: bool = False
    VERSION: str = "1.0.0"
    DESCRIPTION: str = "CultureSense AI - Enterprise Cultural Intelligence Platform"
    
    BACKEND_CORS_ORIGINS: List[str] = ["*"]
    
    DATABASE_URL: Optional[str] = None
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 20
    DATABASE_POOL_TIMEOUT: int = 30
    DATABASE_POOL_RECYCLE: int = 3600
    
    SECRET_KEY: str = "CHANGE-THIS-IN-PRODUCTION-USE-STRONG-RANDOM-KEY"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24
    
    STATIC_DIR: Path = BASE_DIR / "static"
    HTML_DIR: Path = BASE_DIR / "pages"
    LOG_DIR: Path = BASE_DIR / "logs"
    
    LOG_LEVEL: str = "INFO"
    LOG_FILE_MAX_BYTES: int = 10 * 1024 * 1024
    LOG_FILE_BACKUP_COUNT: int = 7
    
    ZHIPU_API_KEY: Optional[str] = None
    ZHIPU_API_URL: str = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
    
    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()
