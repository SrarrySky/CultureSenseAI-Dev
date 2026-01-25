from fastapi import APIRouter

router = APIRouter()

@router.get("/health")
def health_check():
    """健康检查端点"""
    return {"status": "ok", "message": "CultureSenseAI API is running"}
