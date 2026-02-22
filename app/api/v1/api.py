from fastapi import APIRouter
from app.api.v1.endpoints import health, users, enterprises, admin, ai, tickets, experts, live_support, media, pairings, roi

api_router = APIRouter()

api_router.include_router(health.router, tags=["health"])
api_router.include_router(users.router, prefix="/auth", tags=["auth"])
api_router.include_router(enterprises.router, prefix="/enterprises", tags=["enterprises"])
api_router.include_router(admin.router, prefix="/admin", tags=["admin"])
api_router.include_router(ai.router, prefix="/ai", tags=["ai"])
api_router.include_router(tickets.router, prefix="/tickets", tags=["tickets"])
api_router.include_router(experts.router, prefix="/experts", tags=["experts"])
api_router.include_router(live_support.router, prefix="/live-support", tags=["live-support"])
api_router.include_router(media.router, prefix="/media", tags=["media"])
api_router.include_router(pairings.router, prefix="/expert-enterprise-pairings", tags=["expert-enterprise-pairings"])
api_router.include_router(roi.router, prefix="/roi", tags=["roi"])
