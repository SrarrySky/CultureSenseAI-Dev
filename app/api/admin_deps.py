from typing import Generator, Optional
from fastapi import Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.db.models import User

def get_current_admin_user(request: Request, db: Session = Depends(get_db)):
    """获取当前管理员用户"""
    username = request.cookies.get("username")
    is_admin = request.cookies.get("is_admin")
    
    if not username:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated"
        )
    
    if is_admin != "true":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized as admin"
        )
    
    user = db.query(User).filter(User.username == username).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    if not user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized as admin"
        )
    
    return user

def get_current_platform_admin_user(request: Request, db: Session = Depends(get_db)):
    """获取当前平台管理员用户"""
    username = request.cookies.get("username")
    is_platform_admin = request.cookies.get("is_platform_admin")
    
    if not username:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated"
        )
    
    if is_platform_admin != "true":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized as platform admin"
        )
    
    # 对于平台管理员，我们不依赖数据库中的密码验证
    # 因为我们已经在登录时验证了密码
    # 我们只需要确保用户在数据库中存在
    user = db.query(User).filter(User.username == username).first()
    if not user:
        # 如果平台管理员用户不存在，创建一个默认的平台管理员用户
        # 使用空的密码哈希，因为我们在登录时已经验证了密码
        user = User(
            username=username,
            email="platform_admin@example.com",
            password_hash="",
            enterprise_id=0,
            is_admin=True,
            is_platform_admin=True,
            position="平台管理员"
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    
    if not user.is_platform_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized as platform admin"
        )
    
    return user

def get_current_user(request: Request, db: Session = Depends(get_db)):
    """获取当前用户"""
    username = request.cookies.get("username")
    
    if not username:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated"
        )
    
    user = db.query(User).filter(User.username == username).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return user
