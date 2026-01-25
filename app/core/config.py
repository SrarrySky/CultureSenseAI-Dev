from pydantic_settings import BaseSettings
from typing import Optional
import os
from pathlib import Path

# 获取项目根目录
BASE_DIR = Path(__file__).resolve().parent.parent.parent

class Settings(BaseSettings):
    """应用配置类"""
    # 应用基本配置
    PROJECT_NAME: str = "CultureSenseAI"
    API_V1_STR: str = "/api/v1"
    DEBUG: bool = True
    
    # 跨域配置
    BACKEND_CORS_ORIGINS: list[str] = ["*"]
    
    # 数据库配置（示例，根据实际使用的数据库调整）
    DATABASE_URL: Optional[str] = None
    
    # 静态文件配置
    STATIC_DIR: Path = BASE_DIR / "static"
    HTML_DIR: Path = BASE_DIR / "pages"
    
    class Config:
        env_file = ".env"
        case_sensitive = True

# 创建全局配置实例
settings = Settings()
