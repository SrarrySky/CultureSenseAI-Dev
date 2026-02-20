from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from datetime import datetime
from typing import Dict, Any
from app.db.session import get_db

router = APIRouter()


@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    """
    健康检查端点
    
    检查服务状态和数据库连接
    """
    health_status: Dict[str, Any] = {
        "status": "ok",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "service": "CultureSenseAI API",
        "version": "1.0.0",
        "checks": {}
    }
    
    try:
        db.execute(text("SELECT 1"))
        health_status["checks"]["database"] = {
            "status": "healthy",
            "type": "sqlite" if "sqlite" in str(db.bind.url) else "postgresql"
        }
    except Exception as e:
        health_status["status"] = "degraded"
        health_status["checks"]["database"] = {
            "status": "unhealthy",
            "error": str(e)
        }
    
    return health_status


@router.get("/health/ready")
def readiness_check(db: Session = Depends(get_db)):
    """
    就绪检查端点
    
    用于 Kubernetes 等容器编排系统的就绪探针
    """
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ready"}
    except Exception as e:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=503,
            detail=f"Service not ready: {str(e)}"
        )


@router.get("/health/live")
def liveness_check():
    """
    存活检查端点
    
    用于 Kubernetes 等容器编排系统的存活探针
    """
    return {"status": "alive"}
