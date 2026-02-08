from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.db.session import get_db
from app.db.crud import crud_enterprise
from app.schemas.enterprise import EnterpriseBase, EnterpriseCreate, EnterpriseUpdate, EnterpriseResponse
from app.api.deps import get_current_active_user
from app.schemas.user import UserResponse

router = APIRouter()

@router.post("/", response_model=EnterpriseResponse, status_code=status.HTTP_201_CREATED)
def create_enterprise(
    enterprise: EnterpriseCreate,
    db: Session = Depends(get_db),
    current_user: UserResponse = Depends(get_current_active_user)
):
    """创建新企业"""
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权限创建企业"
        )
    
    db_enterprise = crud_enterprise.get_enterprise_by_name(db, name=enterprise.name)
    if db_enterprise:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="企业名称已存在"
        )
    
    return crud_enterprise.create_enterprise(db=db, enterprise=enterprise)

@router.get("/", response_model=List[EnterpriseResponse])
def get_enterprises(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: UserResponse = Depends(get_current_active_user)
):
    """获取企业列表"""
    enterprises = crud_enterprise.get_enterprises(db, skip=skip, limit=limit)
    return enterprises

@router.get("/{enterprise_id}", response_model=EnterpriseResponse)
def get_enterprise(
    enterprise_id: int,
    db: Session = Depends(get_db),
    current_user: UserResponse = Depends(get_current_active_user)
):
    """获取企业详情"""
    db_enterprise = crud_enterprise.get_enterprise(db, enterprise_id=enterprise_id)
    if db_enterprise is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="企业不存在"
        )
    
    # 只有企业管理员或该企业的用户可以查看企业详情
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
    current_user: UserResponse = Depends(get_current_active_user)
):
    """更新企业信息"""
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权限更新企业信息"
        )
    
    db_enterprise = crud_enterprise.get_enterprise(db, enterprise_id=enterprise_id)
    if db_enterprise is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="企业不存在"
        )
    
    return crud_enterprise.update_enterprise(db=db, enterprise_id=enterprise_id, enterprise=enterprise)

@router.delete("/{enterprise_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_enterprise(
    enterprise_id: int,
    db: Session = Depends(get_db),
    current_user: UserResponse = Depends(get_current_active_user)
):
    """删除企业"""
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权限删除企业"
        )
    
    db_enterprise = crud_enterprise.get_enterprise(db, enterprise_id=enterprise_id)
    if db_enterprise is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="企业不存在"
        )
    
    crud_enterprise.delete_enterprise(db=db, enterprise_id=enterprise_id)
    return None
