from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import logging

from app.services.zhipu import zhipu_service

logger = logging.getLogger(__name__)
router = APIRouter()
security = HTTPBearer(auto_error=False)


class TrendItem(BaseModel):
    name: str
    country: str
    platform: str
    vol: str
    days: int
    tags: str


class TrendScriptRequest(BaseModel):
    item: TrendItem
    thinkingEnabled: bool = False


class RiskAnalysisRequest(BaseModel):
    fileName: str
    fileType: str
    fileSize: float


class RiskAnalysisResponse(BaseModel):
    riskLevel: str
    riskType: str
    description: str
    severity: int
    suggestions: List[str]
    affectedRegions: List[str]


class TrendScriptResponse(BaseModel):
    result: str


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    if credentials is None:
        return None
    return credentials.credentials


@router.post("/risk/analyze", response_model=RiskAnalysisResponse)
async def analyze_risk(request: RiskAnalysisRequest, token: str = Depends(get_current_user)):
    try:
        logger.info(f"Risk analysis request for file: {request.fileName}")
        result = await zhipu_service.analyze_content_risk(
            file_name=request.fileName,
            file_type=request.fileType,
            file_size=request.fileSize,
        )
        logger.info(f"Risk analysis completed for file: {request.fileName}, level: {result.get('riskLevel')}")
        return RiskAnalysisResponse(**result)
    except ValueError as e:
        logger.error(f"Risk analysis validation error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Risk analysis failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"分析失败: {str(e)}")


@router.post("/trend/script", response_model=TrendScriptResponse)
async def generate_trend_script(request: TrendScriptRequest, token: str = Depends(get_current_user)):
    try:
        logger.info(f"Trend script request for: {request.item.name} - {request.item.country}")
        item_dict = request.item.model_dump()
        result = await zhipu_service.generate_trend_script(
            item=item_dict,
            thinking_enabled=request.thinkingEnabled,
        )
        logger.info(f"Trend script generated for: {request.item.name}")
        return TrendScriptResponse(result=result)
    except ValueError as e:
        logger.error(f"Trend script validation error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Trend script generation failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"脚本生成失败: {str(e)}")
