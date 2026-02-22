from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Optional
from pydantic import BaseModel, Field
from app.db.session import get_db
from app.db.models import User
from app.api.deps import get_current_active_user
import math
import random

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


class ROISimulationResponse(BaseModel):
    total_budget: float
    roas: float
    estimated_revenue: float
    platforms: list[PlatformROI]
    attribution_breakdown: dict
    recommendations: list[str]
    confidence_score: float


PLATFORM_BASE_ROAS = {
    "tiktok": 3.5,
    "shopee": 2.8,
    "lazada": 2.5,
    "instagram": 3.2
}

PLATFORM_CONVERSION_RATES = {
    "tiktok": 0.035,
    "shopee": 0.045,
    "lazada": 0.040,
    "instagram": 0.030
}

PLATFORM_CTR = {
    "tiktok": 0.025,
    "shopee": 0.032,
    "lazada": 0.028,
    "instagram": 0.022
}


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
    
    platforms_data = []
    total_estimated_revenue = 0
    
    platform_configs = [
        ("tiktok", request.tiktok),
        ("shopee", request.shopee),
        ("lazada", request.lazada),
        ("instagram", request.instagram)
    ]
    
    for platform_name, percentage in platform_configs:
        if percentage <= 0:
            continue
        
        budget_allocation = request.budget * (percentage / 100)
        
        base_roas = PLATFORM_BASE_ROAS[platform_name]
        base_conversion = PLATFORM_CONVERSION_RATES[platform_name]
        base_ctr = PLATFORM_CTR[platform_name]
        
        optimized_roas = calculate_optimized_roas(
            platform_name, 
            percentage, 
            base_roas,
            request.budget
        )
        
        estimated_revenue = budget_allocation * optimized_roas
        total_estimated_revenue += estimated_revenue
        
        noise = random.uniform(-0.05, 0.05)
        actual_conversion = base_conversion * (1 + noise)
        actual_ctr = base_ctr * (1 + noise)
        
        platforms_data.append(PlatformROI(
            platform=platform_name.capitalize(),
            percentage=percentage,
            budget_allocation=round(budget_allocation, 2),
            estimated_revenue=round(estimated_revenue, 2),
            roas=round(optimized_roas, 2),
            conversion_rate=round(actual_conversion * 100, 2),
            ctr=round(actual_ctr * 100, 2)
        ))
    
    overall_roas = total_estimated_revenue / request.budget if request.budget > 0 else 0
    
    attribution_breakdown = calculate_attribution_breakdown(platforms_data)
    recommendations = generate_recommendations(request, platforms_data, overall_roas)
    confidence_score = calculate_confidence_score(request, platforms_data)
    
    return ROISimulationResponse(
        total_budget=request.budget,
        roas=round(overall_roas, 2),
        estimated_revenue=round(total_estimated_revenue, 2),
        platforms=platforms_data,
        attribution_breakdown=attribution_breakdown,
        recommendations=recommendations,
        confidence_score=round(confidence_score, 2)
    )


def calculate_optimized_roas(platform: str, percentage: int, base_roas: float, total_budget: float) -> float:
    optimization_factor = 1.0
    
    if platform == "tiktok":
        if 50 <= percentage <= 70:
            optimization_factor = 1.15
        elif percentage > 70:
            optimization_factor = 0.95
        else:
            optimization_factor = 1.0
    
    elif platform == "shopee":
        if 20 <= percentage <= 35:
            optimization_factor = 1.12
        elif percentage > 40:
            optimization_factor = 0.90
        else:
            optimization_factor = 1.0
    
    elif platform == "lazada":
        if 10 <= percentage <= 25:
            optimization_factor = 1.08
        elif percentage > 30:
            optimization_factor = 0.92
        else:
            optimization_factor = 1.0
    
    elif platform == "instagram":
        if 10 <= percentage <= 20:
            optimization_factor = 1.10
        elif percentage > 25:
            optimization_factor = 0.88
        else:
            optimization_factor = 1.0
    
    budget_factor = 1.0
    if total_budget >= 50000:
        budget_factor = 1.05
    elif total_budget >= 100000:
        budget_factor = 1.10
    
    return base_roas * optimization_factor * budget_factor


def calculate_attribution_breakdown(platforms: list[PlatformROI]) -> dict:
    total_revenue = sum(p.estimated_revenue for p in platforms)
    
    if total_revenue == 0:
        return {"first_touch": {}, "last_touch": {}, "multi_touch": {}}
    
    first_touch = {}
    last_touch = {}
    multi_touch = {}
    
    for p in platforms:
        platform_lower = p.platform.lower()
        revenue_share = p.estimated_revenue / total_revenue
        
        first_touch[platform_lower] = round(revenue_share * 0.4, 3)
        last_touch[platform_lower] = round(revenue_share * 0.35, 3)
        multi_touch[platform_lower] = round(revenue_share * 0.25, 3)
    
    return {
        "first_touch": first_touch,
        "last_touch": last_touch,
        "multi_touch": multi_touch
    }


def generate_recommendations(
    request: ROISimulationRequest, 
    platforms: list[PlatformROI], 
    overall_roas: float
) -> list[str]:
    recommendations = []
    
    if request.tiktok > 70:
        recommendations.append("TikTok占比过高(>70%)，建议分散至Shopee/Lazada以降低风险")
    elif request.tiktok < 30 and request.budget > 30000:
        recommendations.append("TikTok占比较低，建议提高至40-60%以获得更好的品牌曝光效果")
    
    if request.shopee < 15:
        recommendations.append("Shopee占比较低，建议提高至20-30%以覆盖东南亚电商核心用户")
    
    if request.lazada < 5:
        recommendations.append("Lazada占比过低，建议至少保持10%以覆盖东南亚市场")
    
    if request.instagram < 5:
        recommendations.append("Instagram占比较低，建议保持10-15%以增强品牌视觉营销")
    
    if overall_roas > 3.5:
        recommendations.append(f"当前ROAS({overall_roas:.2f})表现优秀，建议保持当前投放策略")
    elif overall_roas < 2.5:
        recommendations.append(f"当前ROAS({overall_roas:.2f})偏低，建议优化平台占比分配")
    
    if request.budget < 20000:
        recommendations.append("预算较低，建议集中投放1-2个核心平台以提高效果")
    elif request.budget > 80000:
        recommendations.append("预算充足，建议多平台组合投放并配合品牌营销活动")
    
    if not recommendations:
        recommendations.append("当前投放策略配置合理，建议持续监控效果数据")
    
    return recommendations


def calculate_confidence_score(request: ROISimulationRequest, platforms: list[PlatformROI]) -> float:
    score = 0.7
    
    active_platforms = len([p for p in platforms if p.percentage > 0])
    if 2 <= active_platforms <= 4:
        score += 0.1
    
    if 40 <= request.tiktok <= 70:
        score += 0.05
    
    if 15 <= request.shopee <= 35:
        score += 0.05
    
    if 10 <= request.lazada <= 25:
        score += 0.03
    
    if 5 <= request.instagram <= 20:
        score += 0.02
    
    if request.budget >= 30000:
        score += 0.05
    
    return min(score, 0.95)
