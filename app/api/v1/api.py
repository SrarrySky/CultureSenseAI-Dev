from fastapi import APIRouter
from app.api.v1.endpoints import health, users, enterprises

api_router = APIRouter()

# 注册各端点
api_router.include_router(health.router, tags=["health"])
api_router.include_router(users.router, tags=["users"])
api_router.include_router(enterprises.router, prefix="/enterprises", tags=["enterprises"])
