from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import timedelta
from app.api.deps import get_current_active_user, create_access_token
from app.db.session import get_db
from app.db.crud import crud_user
from app.schemas.user import UserResponse, Token, UserLogin
from app.core.config import settings
from app.core.middleware import login_rate_limiter

router = APIRouter()

@router.post("/login", response_model=Token)
def login(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    client_ip = request.client.host if request.client else "unknown"
    
    if login_rate_limiter.is_blocked(client_ip):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"登录尝试次数过多，请稍后再试"
        )
    
    user = crud_user.authenticate(db, form_data.username, form_data.password)
    if not user:
        login_rate_limiter.record_attempt(
            client_ip,
            max_requests=settings.LOGIN_RATE_LIMIT_REQUESTS,
            window_seconds=settings.LOGIN_RATE_LIMIT_WINDOW_SECONDS
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if user.status != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="用户已被禁用"
        )
    
    login_rate_limiter.clear_attempts(client_ip)
    crud_user.update_last_login(db, user.id)
    
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={
            "sub": user.username,
            "user_id": user.id,
            "enterprise_id": user.enterprise_id,
            "is_admin": user.is_admin,
            "is_platform_admin": user.is_platform_admin
        },
        expires_delta=access_token_expires
    )
    
    return Token(
        access_token=access_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    )

@router.post("/login/json", response_model=Token)
def login_json(
    login_data: UserLogin,
    request: Request,
    db: Session = Depends(get_db)
):
    client_ip = request.client.host if request.client else "unknown"
    
    if login_rate_limiter.is_blocked(client_ip):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"登录尝试次数过多，请稍后再试"
        )
    
    user = crud_user.authenticate(db, login_data.username, login_data.password)
    if not user:
        login_rate_limiter.record_attempt(
            client_ip,
            max_requests=settings.LOGIN_RATE_LIMIT_REQUESTS,
            window_seconds=settings.LOGIN_RATE_LIMIT_WINDOW_SECONDS
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误"
        )
    
    if user.status != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="用户已被禁用"
        )
    
    login_rate_limiter.clear_attempts(client_ip)
    crud_user.update_last_login(db, user.id)
    
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={
            "sub": user.username,
            "user_id": user.id,
            "enterprise_id": user.enterprise_id,
            "is_admin": user.is_admin,
            "is_platform_admin": user.is_platform_admin
        },
        expires_delta=access_token_expires
    )
    
    return Token(
        access_token=access_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    )

@router.get("/me", response_model=UserResponse)
def read_users_me(current_user = Depends(get_current_active_user)):
    return UserResponse.model_validate(current_user)

@router.post("/logout")
def logout(current_user = Depends(get_current_active_user)):
    return {"message": "登出成功"}
