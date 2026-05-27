from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Optional
from pydantic import BaseModel, Field
from app.db.session import get_db
from app.db.models import User
from app.api.deps import get_current_active_user
from app.services.roi_engine import simulate_roi as run_roi_simulation

router = APIRouter()


class ROISimulationRequest(BaseModel):
    budget: float = Field(..., ge=1000, le=1000000, description="总预算")
    tiktok: int = Field(..., ge=0, le=100, description="TikTok占比百分比")
    shopee: int = Field(..., ge=0, le=100, description="Shopee占比百分比")
    lazada: int = Field(..., ge=0, le=100, description="Lazada占比百分比")
    instagram: int = Field(..., ge=0, le=100, description="Instagram占比百分比")


class PlatformROI(BaseModel):
    platform: str
    percentage: int
    budget_allocation: float
    estimated_revenue: float
    roas: float
    conversion_rate: float
    ctr: float
    estimated_orders: Optional[float] = None
    cpa: Optional[float] = None
    impressions: Optional[int] = None
    clicks: Optional[int] = None
    efficiency_score: Optional[float] = None


class ROISimulationResponse(BaseModel):
    total_budget: float
    roas: float
    estimated_revenue: float
    estimated_orders: Optional[float] = None
    avg_cpa: Optional[float] = None
    portfolio_synergy: Optional[float] = None
    platforms: list[PlatformROI]
    attribution_breakdown: dict
    recommendations: list[str]
    confidence_score: float


@router.post(
    "/simulate",
    response_model=ROISimulationResponse,
    summary="ROI模拟计算"
)
def simulate_roi(
    request: ROISimulationRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_active_user)
):
    total_percentage = request.tiktok + request.shopee + request.lazada + request.instagram

    if abs(total_percentage - 100) > 1:
        raise HTTPException(
            status_code=400,
            detail=f"平台占比总和必须为100%，当前为{total_percentage}%"
        )

    result = run_roi_simulation(
        budget=request.budget,
        tiktok=request.tiktok,
        shopee=request.shopee,
        lazada=request.lazada,
        instagram=request.instagram,
    )

    platforms_data = [
        PlatformROI(
            platform=p["platform"],
            percentage=p["percentage"],
            budget_allocation=p["budget_allocation"],
            estimated_revenue=p["estimated_revenue"],
            roas=p["roas"],
            conversion_rate=p["conversion_rate"],
            ctr=p["ctr"],
            estimated_orders=p.get("estimated_orders"),
            cpa=p.get("cpa"),
            impressions=p.get("impressions"),
            clicks=p.get("clicks"),
            efficiency_score=p.get("efficiency_score"),
        )
        for p in result["platforms"]
    ]

    return ROISimulationResponse(
        total_budget=result["total_budget"],
        roas=result["roas"],
        estimated_revenue=result["estimated_revenue"],
        estimated_orders=result.get("estimated_orders"),
        avg_cpa=result.get("avg_cpa"),
        portfolio_synergy=result.get("portfolio_synergy"),
        platforms=platforms_data,
        attribution_breakdown=result["attribution_breakdown"],
        recommendations=result["recommendations"],
        confidence_score=result["confidence_score"],
    )
