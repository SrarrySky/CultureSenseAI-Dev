from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional

from app.db.session import get_db
from app.db.crud import crud_enterprise
from app.db.models import User
from app.schemas.enterprise import EnterpriseCreate, EnterpriseUpdate, EnterpriseResponse, EnterpriseListResponse
from app.api.deps import get_current_active_user, get_current_admin_user

router = APIRouter()

@router.post("/", response_model=EnterpriseResponse, status_code=status.HTTP_201_CREATED)
def create_enterprise(
    enterprise: EnterpriseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user)
):
    """创建新企业"""
    db_enterprise = crud_enterprise.get_by_name(db, name=enterprise.name)
    if db_enterprise:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="企业名称已存在"
        )
    
    return crud_enterprise.create(db=db, enterprise=enterprise)

@router.get("/", response_model=EnterpriseListResponse)
def get_enterprises(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    status: Optional[str] = None,
    industry: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """获取企业列表"""
    skip = (page - 1) * page_size
    enterprises = crud_enterprise.get_multi(
        db, skip=skip, limit=page_size,
        status=status, industry=industry, search=search
    )
    total = crud_enterprise.get_count(db, status=status, industry=industry)
    return EnterpriseListResponse(
        items=[EnterpriseResponse.model_validate(e) for e in enterprises],
        total=total,
        page=page,
        page_size=page_size
    )

@router.get("/{enterprise_id}", response_model=EnterpriseResponse)
def get_enterprise(
    enterprise_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """获取企业详情"""
    db_enterprise = crud_enterprise.get(db, enterprise_id=enterprise_id)
    if db_enterprise is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="企业不存在"
        )
    
    if not current_user.is_admin and current_user.enterprise_id != enterprise_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权限查看该企业信息"
        )
    
    return db_enterprise

@router.put("/{enterprise_id}", response_model=EnterpriseResponse)
def update_enterprise(
    enterprise_id: int,
    enterprise: EnterpriseUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user)
):
    """更新企业信息"""
    db_enterprise = crud_enterprise.get(db, enterprise_id=enterprise_id)
    if db_enterprise is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="企业不存在"
        )
    
    if enterprise.name and enterprise.name != db_enterprise.name:
        if crud_enterprise.get_by_name(db, enterprise.name):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="企业名称已存在"
            )
    
    return crud_enterprise.update(db=db, enterprise_id=enterprise_id, enterprise=enterprise)

@router.delete("/{enterprise_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_enterprise(
    enterprise_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user)
):
    """删除企业"""
    db_enterprise = crud_enterprise.get(db, enterprise_id=enterprise_id)
    if db_enterprise is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="企业不存在"
        )
    
    crud_enterprise.delete(db=db, enterprise_id=enterprise_id)
    return None
