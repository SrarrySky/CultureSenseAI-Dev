from fastapi import APIRouter
from app.api.v1.endpoints import health, users, enterprises, admin

api_router = APIRouter()

api_router.include_router(health.router, tags=["health"])
api_router.include_router(users.router, prefix="/auth", tags=["auth"])
api_router.include_router(enterprises.router, prefix="/enterprises", tags=["enterprises"])
api_router.include_router(admin.router, prefix="/admin", tags=["admin"])
