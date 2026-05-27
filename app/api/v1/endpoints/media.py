import os
import uuid
import time
import json
import logging
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, HTTPException, UploadFile, File, Depends, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db
from app.db.crud import crud_zhipu_api_log, crud_user
from app.api.deps import decode_token
from app.services.zhipu import zhipu_service, ZhipuApiResponse

logger = logging.getLogger(__name__)
router = APIRouter()

UPLOAD_DIR = settings.UPLOAD_DIR
VIDEO_DIR = settings.VIDEO_DIR

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(VIDEO_DIR, exist_ok=True)


class VideoUploadResponse(BaseModel):
    success: bool
    file_id: str
    file_name: str
    file_type: str
    file_size: float
    access_url: str
    message: str


class VideoAnalysisResponse(BaseModel):
    riskLevel: str
    riskType: str
    description: str
    severity: int
    suggestions: list
    affectedRegions: list
    file_id: Optional[str] = None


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


def generate_file_id() -> str:
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    random_str = uuid.uuid4().hex[:8]
    return f"{timestamp}_{random_str}"


def get_file_extension(filename: str) -> str:
    if '.' in filename:
        return filename.rsplit('.', 1)[1].lower()
    return ''


@router.post("/upload", response_model=VideoUploadResponse)
async def upload_video(
    file: UploadFile = File(...),
    request: Request = None,
    db: Session = Depends(get_db)
):
    user_id, enterprise_id = await get_current_user_info(request, db)
    
    if not file:
        raise HTTPException(status_code=400, detail="未提供文件")
    
    file_type = file.content_type or ""
    allowed_types = settings.ALLOWED_VIDEO_TYPES + settings.ALLOWED_IMAGE_TYPES
    
    if file_type not in allowed_types:
        ext = get_file_extension(file.filename or "")
        if ext in ['mp4', 'mov', 'avi', 'webm']:
            file_type = f"video/{ext}"
        elif ext in ['jpg', 'jpeg', 'png', 'webp']:
            file_type = f"image/{ext}"
        else:
            raise HTTPException(
                status_code=400, 
                detail=f"不支持的文件类型: {file_type}。支持的类型: MP4, MOV, AVI, WebM, JPG, PNG"
            )
    
    content = await file.read()
    file_size_mb = len(content) / (1024 * 1024)
    
    if file_size_mb > settings.MAX_VIDEO_SIZE_MB:
        raise HTTPException(
            status_code=413,
            detail=f"文件过大 ({file_size_mb:.2f}MB)，最大支持 {settings.MAX_VIDEO_SIZE_MB}MB"
        )
    
    file_id = generate_file_id()
    ext = get_file_extension(file.filename or "")
    safe_filename = f"{file_id}.{ext}" if ext else file_id
    
    file_path = os.path.join(VIDEO_DIR, safe_filename)
    
    with open(file_path, 'wb') as f:
        f.write(content)
    
    access_url = f"/api/v1/media/video/{file_id}"
    
    logger.info(f"Video uploaded: {safe_filename}, size: {file_size_mb:.2f}MB, user: {user_id}")
    
    return VideoUploadResponse(
        success=True,
        file_id=file_id,
        file_name=file.filename or "unknown",
        file_type=file_type,
        file_size=round(file_size_mb, 2),
        access_url=access_url,
        message="文件上传成功"
    )


@router.get("/video/{file_id}")
async def get_video(file_id: str):
    for ext in ['mp4', 'mov', 'avi', 'webm', 'jpg', 'jpeg', 'png', 'webp']:
        file_path = os.path.join(VIDEO_DIR, f"{file_id}.{ext}")
        if os.path.exists(file_path):
            media_type = "video/mp4"
            if ext in ['mov']:
                media_type = "video/quicktime"
            elif ext in ['avi']:
                media_type = "video/x-msvideo"
            elif ext in ['webm']:
                media_type = "video/webm"
            elif ext in ['jpg', 'jpeg']:
                media_type = "image/jpeg"
            elif ext in ['png']:
                media_type = "image/png"
            elif ext in ['webp']:
                media_type = "image/webp"
            
            return FileResponse(
                file_path,
                media_type=media_type,
                headers={
                    "Accept-Ranges": "bytes",
                    "Cache-Control": "public, max-age=3600"
                }
            )
    
    raise HTTPException(status_code=404, detail="文件不存在")


@router.post("/analyze/{file_id}", response_model=VideoAnalysisResponse)
async def analyze_video(
    file_id: str,
    request: Request,
    db: Session = Depends(get_db)
):
    user_id, enterprise_id = await get_current_user_info(request, db)
    ip_address, user_agent = get_client_info(request)
    
    start_time = time.time()
    status = "success"
    error_message = None
    response_content = None
    prompt_tokens = None
    completion_tokens = None
    total_tokens = None
    request_id = None
    
    file_path = None
    file_type = None
    file_size_mb = 0
    
    for ext in ['mp4', 'mov', 'avi', 'webm', 'jpg', 'jpeg', 'png', 'webp']:
        potential_path = os.path.join(VIDEO_DIR, f"{file_id}.{ext}")
        if os.path.exists(potential_path):
            file_path = potential_path
            file_type = f"video/{ext}" if ext in ['mp4', 'mov', 'avi', 'webm'] else f"image/{ext}"
            file_size_mb = os.path.getsize(file_path) / (1024 * 1024)
            break
    
    if not file_path:
        raise HTTPException(status_code=404, detail="文件不存在")
    
    try:
        logger.info(f"Video analysis request for file: {file_id}")
        
        base_url = str(request.base_url).rstrip('/')
        video_url = f"{base_url}/api/v1/media/video/{file_id}"
        
        api_response: ZhipuApiResponse = await zhipu_service.analyze_video_content(
            video_url=video_url,
            file_type=file_type,
            file_size=file_size_mb,
            file_path=file_path
        )
        
        result = api_response.content
        prompt_tokens = api_response.prompt_tokens
        completion_tokens = api_response.completion_tokens
        total_tokens = api_response.total_tokens
        request_id = api_response.request_id
        
        response_content = json.dumps(result, ensure_ascii=False)
        logger.info(f"Video analysis completed for file: {file_id}, level: {result.get('riskLevel')}")
        
        return VideoAnalysisResponse(**result, file_id=file_id)
        
    except ValueError as e:
        status = "error"
        error_message = str(e)
        logger.error(f"Video analysis validation error: {str(e)}")
        
        default_result = {
            "riskLevel": "unknown",
            "riskType": "analysis_failed",
            "description": f"分析失败: {str(e)}，请稍后重试",
            "severity": 0,
            "suggestions": ["请检查文件格式是否正确", "确保文件大小不超过限制"],
            "affectedRegions": []
        }
        return VideoAnalysisResponse(**default_result, file_id=file_id)
        
    except Exception as e:
        status = "error"
        error_message = str(e)
        logger.error(f"Video analysis failed: {str(e)}")
        
        default_result = {
            "riskLevel": "unknown",
            "riskType": "analysis_failed",
            "description": f"分析服务暂时不可用: {str(e)}",
            "severity": 0,
            "suggestions": ["请稍后重试", "如问题持续请联系技术支持"],
            "affectedRegions": []
        }
        return VideoAnalysisResponse(**default_result, file_id=file_id)
        
    finally:
        duration_ms = int((time.time() - start_time) * 1000)
        
        crud_zhipu_api_log.create(
            db=db,
            user_id=user_id,
            enterprise_id=enterprise_id,
            api_type="video_analysis",
            model=zhipu_service.VIDEO_MODEL,
            request_content=json.dumps({
                "file_id": file_id,
                "file_type": file_type,
                "file_size": file_size_mb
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


@router.delete("/video/{file_id}")
async def delete_video(
    file_id: str,
    request: Request,
    db: Session = Depends(get_db)
):
    user_id, _ = await get_current_user_info(request, db)
    
    for ext in ['mp4', 'mov', 'avi', 'webm', 'jpg', 'jpeg', 'png', 'webp']:
        file_path = os.path.join(VIDEO_DIR, f"{file_id}.{ext}")
        if os.path.exists(file_path):
            os.remove(file_path)
            logger.info(f"Video deleted: {file_id}, user: {user_id}")
            return {"success": True, "message": "文件已删除"}
    
    raise HTTPException(status_code=404, detail="文件不存在")
