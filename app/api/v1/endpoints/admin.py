from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.db.session import get_db
from app.db.models import User, Enterprise
from app.schemas.user import UserCreate, UserUpdate, UserResponse
from app.schemas.enterprise import EnterpriseCreate, EnterpriseUpdate, EnterpriseResponse
from app.api.admin_deps import get_current_platform_admin_user
from passlib.context import CryptContext
from datetime import datetime

router = APIRouter()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

@router.get("/users", response_model=List[UserResponse])
def get_users(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_platform_admin_user)
):
    """获取用户列表"""
    users = db.query(User).offset(skip).limit(limit).all()
    return users

@router.get("/users/{user_id}", response_model=UserResponse)
def get_user(user_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_platform_admin_user)):
    """获取单个用户"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

@router.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(user: UserCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_platform_admin_user)):
    """创建新用户"""
    db_user = db.query(User).filter(User.username == user.username).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    
    db_user = db.query(User).filter(User.email == user.email).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    hashed_password = get_password_hash(user.password)
    db_user = User(
        username=user.username,
        email=user.email,
        password_hash=hashed_password,
        enterprise_id=user.enterprise_id,
        is_admin=user.is_admin,
        is_platform_admin=user.is_platform_admin,
        position=user.position
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

@router.put("/users/{user_id}", response_model=UserResponse)
def update_user(user_id: int, user: UserUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_platform_admin_user)):
    """更新用户信息"""
    db_user = db.query(User).filter(User.id == user_id).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    update_data = user.dict(exclude_unset=True)
    for field, value in update_data.items():
        if field == "password" and value:
            setattr(db_user, field, get_password_hash(value))
        elif field != "password":
            setattr(db_user, field, value)
    
    db.commit()
    db.refresh(db_user)
    return db_user

@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(user_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_platform_admin_user)):
    """删除用户"""
    db_user = db.query(User).filter(User.id == user_id).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    db.delete(db_user)
    db.commit()
    return None

@router.get("/enterprises", response_model=List[EnterpriseResponse])
def get_enterprises(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_platform_admin_user)
):
    """获取企业列表"""
    enterprises = db.query(Enterprise).offset(skip).limit(limit).all()
    return enterprises

@router.get("/enterprises/{enterprise_id}", response_model=EnterpriseResponse)
def get_enterprise(enterprise_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_platform_admin_user)):
    """获取单个企业"""
    enterprise = db.query(Enterprise).filter(Enterprise.id == enterprise_id).first()
    if not enterprise:
        raise HTTPException(status_code=404, detail="Enterprise not found")
    return enterprise

@router.post("/enterprises", response_model=EnterpriseResponse, status_code=status.HTTP_201_CREATED)
def create_enterprise(enterprise: EnterpriseCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_platform_admin_user)):
    """创建新企业"""
    db_enterprise = db.query(Enterprise).filter(Enterprise.name == enterprise.name).first()
    if db_enterprise:
        raise HTTPException(status_code=400, detail="Enterprise name already exists")
    
    db_enterprise = Enterprise(**enterprise.dict())
    db.add(db_enterprise)
    db.commit()
    db.refresh(db_enterprise)
    return db_enterprise

@router.put("/enterprises/{enterprise_id}", response_model=EnterpriseResponse)
def update_enterprise(enterprise_id: int, enterprise: EnterpriseUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_platform_admin_user)):
    """更新企业信息"""
    db_enterprise = db.query(Enterprise).filter(Enterprise.id == enterprise_id).first()
    if not db_enterprise:
        raise HTTPException(status_code=404, detail="Enterprise not found")
    
    update_data = enterprise.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_enterprise, field, value)
    
    db.commit()
    db.refresh(db_enterprise)
    return db_enterprise

@router.delete("/enterprises/{enterprise_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_enterprise(enterprise_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_platform_admin_user)):
    """删除企业"""
    db_enterprise = db.query(Enterprise).filter(Enterprise.id == enterprise_id).first()
    if not db_enterprise:
        raise HTTPException(status_code=404, detail="Enterprise not found")
    
    db.delete(db_enterprise)
    db.commit()
    return None

@router.get("/stats")
def get_stats(db: Session = Depends(get_db), current_user: User = Depends(get_current_platform_admin_user)):
    """获取统计数据"""
    total_users = db.query(User).count()
    total_enterprises = db.query(Enterprise).count()
    admin_count = db.query(User).filter(User.is_admin == True).count()
    platform_admin_count = db.query(User).filter(User.is_platform_admin == True).count()
    active_enterprises = db.query(Enterprise).filter(Enterprise.status == "active").count()
    
    return {
        "total_users": total_users,
        "total_enterprises": total_enterprises,
        "admin_count": admin_count,
        "platform_admin_count": platform_admin_count,
        "active_enterprises": active_enterprises
    }
