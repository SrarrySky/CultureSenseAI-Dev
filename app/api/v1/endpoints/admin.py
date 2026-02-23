from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
from datetime import datetime, timedelta
from app.db.session import get_db
from app.db.models import User, Enterprise
from app.db.crud import crud_user, crud_enterprise, crud_audit_log
from app.schemas.user import UserCreate, UserUpdate, UserResponse, UserListResponse
from app.schemas.enterprise import EnterpriseCreate, EnterpriseUpdate, EnterpriseResponse, EnterpriseListResponse, EnterpriseStats
from app.api.admin_deps import get_current_platform_admin_user
from app.api.deps import create_access_token
from app.core.config import settings

router = APIRouter()

@router.get("/users", response_model=UserListResponse)
def get_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    enterprise_id: Optional[int] = None,
    status: Optional[str] = None,
    is_admin: Optional[bool] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_platform_admin_user)
):
    skip = (page - 1) * page_size
    users = crud_user.get_multi(
        db, skip=skip, limit=page_size,
        enterprise_id=enterprise_id, status=status,
        is_admin=is_admin, search=search
    )
    total = crud_user.get_count(
        db, enterprise_id=enterprise_id,
        status=status, is_admin=is_admin
    )
    return UserListResponse(
        items=[UserResponse.model_validate(u) for u in users],
        total=total,
        page=page,
        page_size=page_size
    )

@router.get("/users/{user_id}", response_model=UserResponse)
def get_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_platform_admin_user)
):
    user = crud_user.get(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    return UserResponse.model_validate(user)

@router.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    user: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_platform_admin_user)
):
    if crud_user.get_by_username(db, user.username):
        raise HTTPException(status_code=400, detail="用户名已存在")
    
    if crud_user.get_by_email(db, user.email):
        raise HTTPException(status_code=400, detail="邮箱已存在")
    
    if user.enterprise_id:
        enterprise = crud_enterprise.get(db, user.enterprise_id)
        if not enterprise:
            raise HTTPException(status_code=400, detail="企业不存在")
    
    db_user = crud_user.create(db, user)
    
    crud_audit_log.create(
        db, user_id=current_user.id, action="create",
        resource_type="user", resource_id=db_user.id,
        details={"username": db_user.username, "email": db_user.email}
    )
    
    return UserResponse.model_validate(db_user)

@router.put("/users/{user_id}", response_model=UserResponse)
def update_user(
    user_id: int,
    user: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_platform_admin_user)
):
    db_user = crud_user.get(db, user_id)
    if not db_user:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    if user.username and user.username != db_user.username:
        if crud_user.get_by_username(db, user.username):
            raise HTTPException(status_code=400, detail="用户名已存在")
    
    if user.email and user.email != db_user.email:
        if crud_user.get_by_email(db, user.email):
            raise HTTPException(status_code=400, detail="邮箱已存在")
    
    updated_user = crud_user.update(db, user_id, user)
    
    crud_audit_log.create(
        db, user_id=current_user.id, action="update",
        resource_type="user", resource_id=user_id,
        details=user.model_dump(exclude_unset=True)
    )
    
    return UserResponse.model_validate(updated_user)

@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_platform_admin_user)
):
    if user_id == current_user.id:
        raise HTTPException(status_code=400, detail="不能删除自己")
    
    user = crud_user.get(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    crud_audit_log.create(
        db, user_id=current_user.id, action="delete",
        resource_type="user", resource_id=user_id,
        details={"username": user.username}
    )
    
    crud_user.delete(db, user_id)
    return None

@router.get("/enterprises", response_model=EnterpriseListResponse)
def get_enterprises(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    status: Optional[str] = None,
    industry: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_platform_admin_user)
):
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

@router.get("/enterprises/stats", response_model=EnterpriseStats)
def get_enterprise_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_platform_admin_user)
):
    return crud_enterprise.get_stats(db)

@router.get("/enterprises/{enterprise_id}", response_model=EnterpriseResponse)
def get_enterprise(
    enterprise_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_platform_admin_user)
):
    enterprise = crud_enterprise.get(db, enterprise_id)
    if not enterprise:
        raise HTTPException(status_code=404, detail="企业不存在")
    return EnterpriseResponse.model_validate(enterprise)

@router.post("/enterprises", response_model=EnterpriseResponse, status_code=status.HTTP_201_CREATED)
def create_enterprise(
    enterprise: EnterpriseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_platform_admin_user)
):
    if crud_enterprise.get_by_name(db, enterprise.name):
        raise HTTPException(status_code=400, detail="企业名称已存在")
    
    db_enterprise = crud_enterprise.create(db, enterprise)
    
    crud_audit_log.create(
        db, user_id=current_user.id, action="create",
        resource_type="enterprise", resource_id=db_enterprise.id,
        details={"name": db_enterprise.name}
    )
    
    return EnterpriseResponse.model_validate(db_enterprise)

@router.put("/enterprises/{enterprise_id}", response_model=EnterpriseResponse)
def update_enterprise(
    enterprise_id: int,
    enterprise: EnterpriseUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_platform_admin_user)
):
    db_enterprise = crud_enterprise.get(db, enterprise_id)
    if not db_enterprise:
        raise HTTPException(status_code=404, detail="企业不存在")
    
    if enterprise.name and enterprise.name != db_enterprise.name:
        if crud_enterprise.get_by_name(db, enterprise.name):
            raise HTTPException(status_code=400, detail="企业名称已存在")
    
    updated_enterprise = crud_enterprise.update(db, enterprise_id, enterprise)
    
    crud_audit_log.create(
        db, user_id=current_user.id, action="update",
        resource_type="enterprise", resource_id=enterprise_id,
        details=enterprise.model_dump(exclude_unset=True)
    )
    
    return EnterpriseResponse.model_validate(updated_enterprise)

@router.delete("/enterprises/{enterprise_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_enterprise(
    enterprise_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_platform_admin_user)
):
    enterprise = crud_enterprise.get(db, enterprise_id)
    if not enterprise:
        raise HTTPException(status_code=404, detail="企业不存在")
    
    crud_audit_log.create(
        db, user_id=current_user.id, action="delete",
        resource_type="enterprise", resource_id=enterprise_id,
        details={"name": enterprise.name}
    )
    
    crud_enterprise.delete(db, enterprise_id)
    return None

@router.get("/stats")
def get_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_platform_admin_user)
):
    total_users = crud_user.get_count(db)
    active_users = crud_user.get_count(db, status="active")
    admin_count = crud_user.get_count(db, is_admin=True)
    platform_admin_count = crud_user.get_count(db)
    platform_admin_count = db.query(User).filter(User.is_platform_admin == True).count()
    
    enterprise_stats = crud_enterprise.get_stats(db)
    
    return {
        "total_users": total_users,
        "active_users": active_users,
        "inactive_users": total_users - active_users,
        "admin_count": admin_count,
        "platform_admin_count": platform_admin_count,
        "total_enterprises": enterprise_stats["total"],
        "active_enterprises": enterprise_stats["active"],
        "enterprise_by_industry": enterprise_stats["by_industry"],
        "enterprise_by_scale": enterprise_stats["by_scale"]
    }

@router.get("/chart-data")
def get_chart_data(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_platform_admin_user)
):
    now = datetime.utcnow()
    
    enterprise_growth = []
    for i in range(6):
        month_start = now - timedelta(days=(5-i) * 30)
        month_end = month_start + timedelta(days=30)
        count = db.query(func.count(Enterprise.id)).filter(
            Enterprise.created_at >= month_start,
            Enterprise.created_at < month_end,
            Enterprise.is_deleted == False
        ).scalar()
        enterprise_growth.append(count or 0)
    
    months = []
    for i in range(5, -1, -1):
        month_date = now - timedelta(days=i * 30)
        months.append(month_date.strftime("%m月"))
    
    admin_count = db.query(func.count(User.id)).filter(
        User.is_admin == True,
        User.is_deleted == False
    ).scalar()
    
    normal_user_count = db.query(func.count(User.id)).filter(
        User.is_admin == False,
        User.is_platform_admin == False,
        User.is_deleted == False
    ).scalar()
    
    platform_admin_count = db.query(func.count(User.id)).filter(
        User.is_platform_admin == True,
        User.is_deleted == False
    ).scalar()
    
    user_distribution = [
        {"value": admin_count or 0, "name": "企业管理员"},
        {"value": normal_user_count or 0, "name": "普通用户"},
        {"value": platform_admin_count or 0, "name": "平台管理员"}
    ]
    
    industry_stats = db.query(
        Enterprise.industry,
        func.count(Enterprise.id)
    ).filter(
        Enterprise.is_deleted == False
    ).group_by(Enterprise.industry).all()
    
    industry_distribution = [
        {"value": count, "name": industry or "未知"}
        for industry, count in industry_stats
    ]
    
    scale_stats = db.query(
        Enterprise.scale,
        func.count(Enterprise.id)
    ).filter(
        Enterprise.is_deleted == False
    ).group_by(Enterprise.scale).all()
    
    scale_distribution = [
        {"value": count, "name": scale or "未知"}
        for scale, count in scale_stats
    ]
    
    return {
        "enterprise_growth": {
            "months": months,
            "data": enterprise_growth
        },
        "user_distribution": user_distribution,
        "industry_distribution": industry_distribution,
        "scale_distribution": scale_distribution
    }

@router.post("/init-platform-admin")
def init_platform_admin(
    db: Session = Depends(get_db)
):
    existing = db.query(User).filter(User.is_platform_admin == True).first()
    if existing:
        raise HTTPException(status_code=400, detail="平台管理员已存在")
    
    from app.db.crud import hash_password
    
    admin = User(
        username="platform_admin",
        email="platform_admin@culturesense.ai",
        password_hash=hash_password("admin123"),
        enterprise_id=None,
        is_admin=True,
        is_platform_admin=True,
        position="平台管理员",
        status="active"
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)
    
    return {"message": "平台管理员创建成功", "username": "platform_admin", "password": "admin123"}
