import time
import json
from fastapi import APIRouter, HTTPException, Depends, Request, Query
from pydantic import BaseModel
from typing import Optional, List
from sqlalchemy.orm import Session
import logging

from app.services.zhipu import zhipu_service, ZhipuApiResponse
from app.services.trend_mock import generate_mock_trends
from app.core.config import settings
from app.db.session import get_db
from app.db.crud import crud_zhipu_api_log, crud_user, crud_enterprise_dashboard
from app.api.deps import decode_token

logger = logging.getLogger(__name__)
router = APIRouter()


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


async def get_current_user_info(request: Request, db: Session = Depends(get_db)):
    access_token = request.cookies.get("access_token")
    if not access_token:
        return None, None
    
    token_data = decode_token(access_token)
    if not token_data:
        return None, None
    
    user = crud_user.get_by_username(db, token_data.username)
    if not user:
        return None, None
    
    return user.id, user.enterprise_id


def get_client_info(request: Request) -> tuple:
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent", "")[:255]
    return ip_address, user_agent


@router.post("/risk/analyze", response_model=RiskAnalysisResponse)
async def analyze_risk(
    request: RiskAnalysisRequest,
    http_request: Request,
    db: Session = Depends(get_db)
):
    user_id, enterprise_id = await get_current_user_info(http_request, db)
    ip_address, user_agent = get_client_info(http_request)
    
    start_time = time.time()
    status = "success"
    error_message = None
    response_content = None
    prompt_tokens = None
    completion_tokens = None
    total_tokens = None
    request_id = None
    
    try:
        logger.info(f"Risk analysis request for file: {request.fileName}")
        
        api_response: ZhipuApiResponse = await zhipu_service.analyze_content_risk(
            file_name=request.fileName,
            file_type=request.fileType,
            file_size=request.fileSize,
        )
        
        result = api_response.content
        prompt_tokens = api_response.prompt_tokens
        completion_tokens = api_response.completion_tokens
        total_tokens = api_response.total_tokens
        request_id = api_response.request_id
        
        response_content = json.dumps(result, ensure_ascii=False)
        logger.info(f"Risk analysis completed for file: {request.fileName}, level: {result.get('riskLevel')}")
        
        return RiskAnalysisResponse(**result)
        
    except ValueError as e:
        status = "error"
        error_message = str(e)
        logger.error(f"Risk analysis validation error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        status = "error"
        error_message = str(e)
        logger.error(f"Risk analysis failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"分析失败: {str(e)}")
    finally:
        duration_ms = int((time.time() - start_time) * 1000)
        
        crud_zhipu_api_log.create(
            db=db,
            user_id=user_id,
            enterprise_id=enterprise_id,
            api_type="risk_analysis",
            model=zhipu_service.RISK_MODEL,
            request_content=json.dumps({
                "fileName": request.fileName,
                "fileType": request.fileType,
                "fileSize": request.fileSize
            }, ensure_ascii=False),
            response_content=response_content,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            request_id=request_id,
            status=status,
            error_message=error_message,
            duration_ms=duration_ms,
            ip_address=ip_address,
            user_agent=user_agent,
        )


class TrafficTrendItem(BaseModel):
    day: str
    value: int


class CategorySalesItem(BaseModel):
    name: str
    value: int


class DashboardResponse(BaseModel):
    total_impressions: float
    impressions_change: float
    avg_ctr: float
    ctr_change: float
    est_gmv: float
    gmv_change: float
    risk_intercepted: int
    traffic_trend: List[TrafficTrendItem]
    category_sales: List[CategorySalesItem]


class DashboardUpdateRequest(BaseModel):
    total_impressions: Optional[float] = None
    impressions_change: Optional[float] = None
    avg_ctr: Optional[float] = None
    ctr_change: Optional[float] = None
    est_gmv: Optional[float] = None
    gmv_change: Optional[float] = None
    risk_intercepted: Optional[int] = None
    traffic_trend: Optional[List[TrafficTrendItem]] = None
    category_sales: Optional[List[CategorySalesItem]] = None


@router.get("/dashboard", response_model=DashboardResponse)
async def get_dashboard(
    http_request: Request,
    db: Session = Depends(get_db)
):
    user_id, enterprise_id = await get_current_user_info(http_request, db)
    
    if not enterprise_id:
        raise HTTPException(status_code=400, detail="用户未关联企业")
    
    dashboard = crud_enterprise_dashboard.get_or_create(db, enterprise_id)
    
    return DashboardResponse(
        total_impressions=dashboard.total_impressions,
        impressions_change=dashboard.impressions_change,
        avg_ctr=dashboard.avg_ctr,
        ctr_change=dashboard.ctr_change,
        est_gmv=dashboard.est_gmv,
        gmv_change=dashboard.gmv_change,
        risk_intercepted=dashboard.risk_intercepted,
        traffic_trend=[TrafficTrendItem(**item) for item in (dashboard.traffic_trend or [])],
        category_sales=[CategorySalesItem(**item) for item in (dashboard.category_sales or [])]
    )


@router.put("/dashboard", response_model=DashboardResponse)
async def update_dashboard(
    request: DashboardUpdateRequest,
    http_request: Request,
    db: Session = Depends(get_db)
):
    user_id, enterprise_id = await get_current_user_info(http_request, db)
    
    if not enterprise_id:
        raise HTTPException(status_code=400, detail="用户未关联企业")
    
    update_data = request.model_dump(exclude_unset=True)
    
    if request.traffic_trend:
        update_data['traffic_trend'] = [item.model_dump() for item in request.traffic_trend]
    if request.category_sales:
        update_data['category_sales'] = [item.model_dump() for item in request.category_sales]
    
    dashboard = crud_enterprise_dashboard.update(db, enterprise_id, update_data)
    
    if not dashboard:
        raise HTTPException(status_code=404, detail="Dashboard 数据不存在")
    
    logger.info(f"Dashboard updated for enterprise {enterprise_id}")
    
    return DashboardResponse(
        total_impressions=dashboard.total_impressions,
        impressions_change=dashboard.impressions_change,
        avg_ctr=dashboard.avg_ctr,
        ctr_change=dashboard.ctr_change,
        est_gmv=dashboard.est_gmv,
        gmv_change=dashboard.gmv_change,
        risk_intercepted=dashboard.risk_intercepted,
        traffic_trend=[TrafficTrendItem(**item) for item in (dashboard.traffic_trend or [])],
        category_sales=[CategorySalesItem(**item) for item in (dashboard.category_sales or [])]
    )


@router.post("/trend/script", response_model=TrendScriptResponse)
async def generate_trend_script(
    request: TrendScriptRequest,
    http_request: Request,
    db: Session = Depends(get_db)
):
    user_id, enterprise_id = await get_current_user_info(http_request, db)
    ip_address, user_agent = get_client_info(http_request)
    
    start_time = time.time()
    status = "success"
    error_message = None
    response_content = None
    prompt_tokens = None
    completion_tokens = None
    total_tokens = None
    request_id = None
    
    try:
        logger.info(f"Trend script request for: {request.item.name} - {request.item.country}")
        
        item_dict = request.item.model_dump()
        api_response: ZhipuApiResponse = await zhipu_service.generate_trend_script(
            item=item_dict,
            thinking_enabled=request.thinkingEnabled,
        )
        
        result = api_response.content
        prompt_tokens = api_response.prompt_tokens
        completion_tokens = api_response.completion_tokens
        total_tokens = api_response.total_tokens
        request_id = api_response.request_id
        
        response_content = result
        logger.info(f"Trend script generated for: {request.item.name}")
        
        return TrendScriptResponse(result=result)
        
    except ValueError as e:
        status = "error"
        error_message = str(e)
        logger.error(f"Trend script validation error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        status = "error"
        error_message = str(e)
        logger.error(f"Trend script generation failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"脚本生成失败: {str(e)}")
    finally:
        duration_ms = int((time.time() - start_time) * 1000)
        
        crud_zhipu_api_log.create(
            db=db,
            user_id=user_id,
            enterprise_id=enterprise_id,
            api_type="trend_script",
            model=zhipu_service.TREND_MODEL,
            request_content=json.dumps({
                "item": request.item.model_dump(),
                "thinkingEnabled": request.thinkingEnabled
            }, ensure_ascii=False),
            response_content=response_content,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            request_id=request_id,
            status=status,
            error_message=error_message,
            duration_ms=duration_ms,
            ip_address=ip_address,
            user_agent=user_agent,
        )


class TrendDataItem(BaseModel):
    name: str
    country: str
    platform: str
    vol: str
    days: int
    tags: str
    score: Optional[int] = None
    category: Optional[str] = None
    season: Optional[str] = None
    growth_rate: Optional[str] = None
    trend_direction: Optional[str] = None
    competition: Optional[str] = None
    radar: Optional[dict] = None


class TrendMarketSummary(BaseModel):
    top_market: str = ""
    hottest_platform: str = ""
    dominant_category: str = ""
    avg_score: float = 0.0
    surging_count: int = 0


class TrendMeta(BaseModel):
    source: str
    refreshed_at: str
    batch_seed: Optional[int] = None
    total_pool_size: Optional[int] = None
    market_summary: Optional[TrendMarketSummary] = None
    distribution: Optional[dict] = None
    tag_cloud: Optional[List[dict]] = None
    radar_avg: Optional[dict] = None


class TrendDataResponse(BaseModel):
    data: List[TrendDataItem]
    source: str = "web_search"
    request_id: Optional[str] = None
    meta: Optional[TrendMeta] = None


def _build_trend_response(
    items: List[dict],
    source: str,
    request_id: Optional[str] = None,
    meta: Optional[dict] = None,
) -> TrendDataResponse:
    return TrendDataResponse(
        data=[TrendDataItem(**item) for item in items],
        source=source,
        request_id=request_id,
        meta=TrendMeta(**meta) if meta else None,
    )


@router.get("/trend/fetch", response_model=TrendDataResponse)
async def fetch_trend_data(
    http_request: Request,
    refresh: bool = True,
    limit: Optional[int] = None,
    db: Session = Depends(get_db),
):
    user_id, enterprise_id = await get_current_user_info(http_request, db)
    ip_address, user_agent = get_client_info(http_request)
    
    start_time = time.time()
    status = "success"
    error_message = None
    response_content = None
    prompt_tokens = None
    completion_tokens = None
    total_tokens = None
    request_id = None
    batch_size = limit or settings.TREND_MOCK_BATCH_SIZE
    mode = (settings.TREND_DATA_MODE or "mock").lower()

    try:
        # mock 模式：每次 refresh 重新采样 + 热度抖动
        if mode == "mock":
            seed = int(time.time()) if refresh else None
            mock_result = generate_mock_trends(
                count=batch_size,
                seed=seed,
                enterprise_id=enterprise_id,
            )
            trend_data = mock_result["data"]
            response_content = json.dumps(mock_result, ensure_ascii=False)
            logger.info(f"Mock trend data generated: {len(trend_data)} items (seed={mock_result['meta']['batch_seed']})")
            return _build_trend_response(
                trend_data,
                source="mock_simulation",
                meta=mock_result["meta"],
            )

        # live / auto：尝试智谱联网搜索
        if mode in {"live", "auto"}:
            logger.info("Fetching trend data with web search")
            api_response: ZhipuApiResponse = await zhipu_service.fetch_trend_data_with_web_search()
            trend_data = api_response.content
            prompt_tokens = api_response.prompt_tokens
            completion_tokens = api_response.completion_tokens
            total_tokens = api_response.total_tokens
            request_id = api_response.request_id
            response_content = json.dumps(trend_data, ensure_ascii=False)
            logger.info(f"Trend data fetched: {len(trend_data)} items")
            return _build_trend_response(trend_data, source="web_search", request_id=request_id)

        raise ValueError(f"未知的 TREND_DATA_MODE: {mode}")

    except ValueError as e:
        status = "error"
        error_message = str(e)
        logger.error(f"Trend fetch validation error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        status = "error"
        error_message = str(e)
        logger.error(f"Trend fetch failed: {str(e)}")

        # auto 模式失败时回退 mock，保证 refresh 可用
        if mode == "auto":
            mock_result = generate_mock_trends(count=batch_size, enterprise_id=enterprise_id)
            trend_data = mock_result["data"]
            response_content = json.dumps(mock_result, ensure_ascii=False)
            logger.warning("Trend fetch failed, fallback to mock simulation")
            return _build_trend_response(
                trend_data,
                source="mock_fallback",
                meta=mock_result["meta"],
            )

        raise HTTPException(status_code=500, detail=f"获取趋势数据失败: {str(e)}")
    finally:
        duration_ms = int((time.time() - start_time) * 1000)
        
        crud_zhipu_api_log.create(
            db=db,
            user_id=user_id,
            enterprise_id=enterprise_id,
            api_type="trend_fetch",
            model=zhipu_service.TREND_SEARCH_MODEL,
            request_content=json.dumps({"action": "fetch_trend_data"}, ensure_ascii=False),
            response_content=response_content,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            request_id=request_id,
            status=status,
            error_message=error_message,
            duration_ms=duration_ms,
            ip_address=ip_address,
            user_agent=user_agent,
        )
