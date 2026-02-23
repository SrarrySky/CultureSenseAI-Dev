from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import Optional
from app.db.session import get_db
from app.db.models import User
from app.db.crud import crud_expert, crud_live_support_session, crud_live_support_message
from app.api.deps import get_current_active_user
from app.schemas.support import (
    ExpertCreate, ExpertUpdate, ExpertResponse, ExpertListResponse,
    LiveSupportSessionCreate, LiveSupportSessionResponse,
    LiveSupportSessionDetailResponse, LiveSupportSessionListResponse,
    LiveSupportMessageCreate, LiveSupportMessageResponse,
    WaitingQueueResponse
)

router = APIRouter()


@router.post(
    "/",
    response_model=ExpertResponse,
    status_code=status.HTTP_201_CREATED,
    summary="创建专家",
    description="创建新的专家账号（需要管理员权限）"
)
def create_expert(
    expert: ExpertCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    if not current_user.is_platform_admin:
        raise HTTPException(status_code=403, detail="需要平台管理员权限")
    
    existing = crud_expert.get_by_user_id(db, expert.user_id)
    if existing:
        raise HTTPException(status_code=400, detail="该用户已是专家")
    
    db_expert = crud_expert.create(db, expert)
    return db_expert


@router.get(
    "/",
    response_model=ExpertListResponse,
    summary="获取专家列表",
    description="获取专家列表"
)
def get_experts(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    status: Optional[str] = None,
    specialty: Optional[str] = None,
    is_active: Optional[bool] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    skip = (page - 1) * page_size
    experts = crud_expert.get_multi(
        db, skip=skip, limit=page_size,
        status=status, specialty=specialty, is_active=is_active
    )
    total = len(crud_expert.get_multi(db, limit=1000, status=status, specialty=specialty, is_active=is_active))
    
    return ExpertListResponse(
        items=[ExpertResponse.model_validate(e) for e in experts],
        total=total,
        page=page,
        page_size=page_size
    )


@router.get(
    "/available",
    response_model=ExpertListResponse,
    summary="获取可用专家",
    description="获取当前可用的专家列表"
)
def get_available_experts(
    specialty: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    experts = crud_expert.get_available(db, specialty)
    return ExpertListResponse(
        items=[ExpertResponse.model_validate(e) for e in experts],
        total=len(experts),
        page=1,
        page_size=len(experts)
    )


@router.get(
    "/me",
    response_model=ExpertResponse,
    summary="获取当前专家信息",
    description="获取当前登录用户的专家信息"
)
def get_my_expert_info(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    expert = crud_expert.get_by_user_id(db, current_user.id)
    if not expert:
        raise HTTPException(status_code=404, detail="当前用户不是专家")
    return ExpertResponse.model_validate(expert)


@router.put(
    "/me",
    response_model=ExpertResponse,
    summary="更新专家信息",
    description="更新当前专家的信息"
)
def update_my_expert_info(
    expert: ExpertUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    db_expert = crud_expert.get_by_user_id(db, current_user.id)
    if not db_expert:
        raise HTTPException(status_code=404, detail="当前用户不是专家")
    
    updated = crud_expert.update(db, db_expert.id, expert)
    return ExpertResponse.model_validate(updated)


@router.put(
    "/me/status/{expert_status}",
    response_model=ExpertResponse,
    summary="更新在线状态",
    description="更新专家的在线状态"
)
def update_expert_status(
    expert_status: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    valid_statuses = ["online", "busy", "offline", "away"]
    if expert_status not in valid_statuses:
        raise HTTPException(status_code=400, detail="无效的状态值")
    
    db_expert = crud_expert.get_by_user_id(db, current_user.id)
    if not db_expert:
        raise HTTPException(status_code=404, detail="当前用户不是专家")
    
    updated = crud_expert.update_status(db, db_expert.id, expert_status)
    return ExpertResponse.model_validate(updated)


@router.get(
    "/{expert_id}",
    response_model=ExpertResponse,
    summary="获取专家详情",
    description="获取指定专家的详细信息"
)
def get_expert(
    expert_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    expert = crud_expert.get(db, expert_id)
    if not expert:
        raise HTTPException(status_code=404, detail="专家不存在")
    return ExpertResponse.model_validate(expert)


@router.put(
    "/{expert_id}",
    response_model=ExpertResponse,
    summary="更新专家信息",
    description="更新指定专家的信息（需要管理员权限）"
)
def update_expert(
    expert_id: int,
    expert: ExpertUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    if not current_user.is_platform_admin:
        raise HTTPException(status_code=403, detail="需要平台管理员权限")
    
    db_expert = crud_expert.get(db, expert_id)
    if not db_expert:
        raise HTTPException(status_code=404, detail="专家不存在")
    
    updated = crud_expert.update(db, expert_id, expert)
    return ExpertResponse.model_validate(updated)


@router.delete(
    "/{expert_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="删除专家",
    description="删除指定专家（需要管理员权限）"
)
def delete_expert(
    expert_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    if not current_user.is_platform_admin:
        raise HTTPException(status_code=403, detail="需要平台管理员权限")
    
    db_expert = crud_expert.get(db, expert_id)
    if not db_expert:
        raise HTTPException(status_code=404, detail="专家不存在")
    
    crud_expert.remove(db, expert_id)
    return None
