from pydantic_settings import BaseSettings
from typing import Optional, List
from pathlib import Path
import os
import secrets

BASE_DIR = Path(__file__).resolve().parent.parent.parent

def is_production() -> bool:
    return os.getenv("ENVIRONMENT", "development").lower() == "production"

class Settings(BaseSettings):
    PROJECT_NAME: str = "CultureSenseAI"
    API_V1_STR: str = "/api/v1"
    DEBUG: bool = False
    VERSION: str = "1.0.0"
    DESCRIPTION: str = "CultureSense AI - Enterprise Cultural Intelligence Platform"
    ENVIRONMENT: str = "development"
    
    BACKEND_CORS_ORIGINS: List[str] = ["*"]
    
    DATABASE_URL: Optional[str] = None
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 20
    DATABASE_POOL_TIMEOUT: int = 30
    DATABASE_POOL_RECYCLE: int = 3600
    
    SECRET_KEY: str = ""
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24
    
    LOGIN_RATE_LIMIT_REQUESTS: int = 5
    LOGIN_RATE_LIMIT_WINDOW_SECONDS: int = 300
    
    STATIC_DIR: Path = BASE_DIR / "static"
    HTML_DIR: Path = BASE_DIR / "pages"
    LOG_DIR: Path = BASE_DIR / "logs"
    UPLOAD_DIR: Path = BASE_DIR / "uploads"
    VIDEO_DIR: Path = BASE_DIR / "uploads" / "videos"
    
    MAX_VIDEO_SIZE_MB: int = 500
    ALLOWED_VIDEO_TYPES: List[str] = ["video/mp4", "video/quicktime", "video/x-msvideo", "video/webm"]
    ALLOWED_IMAGE_TYPES: List[str] = ["image/jpeg", "image/png", "image/webp"]
    
    LOG_LEVEL: str = "INFO"
    LOG_FILE_MAX_BYTES: int = 10 * 1024 * 1024
    LOG_FILE_BACKUP_COUNT: int = 7
    
    ZHIPU_API_KEY: Optional[str] = "5605e4f604e241259847219fed8cde44.0IVGzGZgvlBQ8STC"
    ZHIPU_API_URL: str = "https://open.bigmodel.cn/api/paas/v4/chat/completions"

    # 趋势预测数据源: mock=本地模拟 | auto=优先智谱失败回退mock | live=仅智谱
    TREND_DATA_MODE: str = "mock"
    TREND_MOCK_BATCH_SIZE: int = 15
    
    class Config:
        env_file = ".env"
        case_sensitive = True
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.SECRET_KEY:
            if is_production():
                raise ValueError(
                    "SECRET_KEY must be set in production environment! "
                    "Generate a secure key with: openssl rand -hex 32"
                )
            self.SECRET_KEY = secrets.token_urlsafe(32)
            if self.DEBUG:
                import warnings
                warnings.warn(
                    "Using auto-generated SECRET_KEY. This is NOT secure for production! "
                    "Set SECRET_KEY environment variable.",
                    UserWarning
                )

settings = Settings()
