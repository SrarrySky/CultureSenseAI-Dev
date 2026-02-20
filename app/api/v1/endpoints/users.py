from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import timedelta
from pydantic import BaseModel, Field
from typing import Optional
from app.api.deps import get_current_active_user, create_access_token
from app.db.session import get_db
from app.db.crud import crud_user
from app.schemas.user import UserResponse, Token, UserLogin, UserUpdate
from app.core.config import settings
from app.core.middleware import login_rate_limiter
from app.db.crud import verify_password

router = APIRouter()


class ChangePasswordRequest(BaseModel):
    old_password: str = Field(..., min_length=1, description="旧密码")
    new_password: str = Field(..., min_length=6, max_length=100, description="新密码")


class UpdateProfileRequest(BaseModel):
    position: Optional[str] = Field(None, max_length=50, description="职级")
    phone: Optional[str] = Field(None, max_length=20, description="手机号")
    avatar: Optional[str] = Field(None, max_length=255, description="头像URL")


class MessageResponse(BaseModel):
    message: str


@router.post(
    "/login",
    response_model=Token,
    summary="用户登录（表单）",
    description="""
    使用用户名和密码登录，返回JWT令牌。
    
    **请求格式**: application/x-www-form-urlencoded
    
    **限流**: 同一IP在5分钟内最多尝试5次
    """,
    responses={
        200: {"description": "登录成功，返回JWT令牌"},
        401: {"description": "用户名或密码错误"},
        403: {"description": "用户已被禁用"},
        429: {"description": "登录尝试次数过多"}
    }
)
def login(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    client_ip = request.client.host if request.client else "unknown"
    
    if login_rate_limiter.is_blocked(client_ip):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="登录尝试次数过多，请稍后再试"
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


@router.post(
    "/login/json",
    response_model=Token,
    summary="用户登录（JSON）",
    description="""
    使用JSON格式登录，返回JWT令牌。
    
    **请求示例**:
    ```json
    {
        "username": "admin",
        "password": "your_password"
    }
    ```
    
    **限流**: 同一IP在5分钟内最多尝试5次
    """,
    responses={
        200: {"description": "登录成功，返回JWT令牌"},
        401: {"description": "用户名或密码错误"},
        403: {"description": "用户已被禁用"},
        429: {"description": "登录尝试次数过多"}
    }
)
def login_json(
    login_data: UserLogin,
    request: Request,
    db: Session = Depends(get_db)
):
    client_ip = request.client.host if request.client else "unknown"
    
    if login_rate_limiter.is_blocked(client_ip):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="登录尝试次数过多，请稍后再试"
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


@router.get(
    "/me",
    response_model=UserResponse,
    summary="获取当前用户信息",
    description="""
    获取当前登录用户的详细信息。
    
    **权限要求**: 需要登录
    """,
    responses={
        200: {"description": "成功获取用户信息"},
        401: {"description": "未授权"}
    }
)
def read_users_me(current_user = Depends(get_current_active_user)):
    return UserResponse.model_validate(current_user)


@router.put(
    "/me",
    response_model=UserResponse,
    summary="更新个人信息",
    description="""
    更新当前用户的个人信息。
    
    **权限要求**: 需要登录
    
    **可更新字段**:
    - `position`: 职级
    - `phone`: 手机号
    - `avatar`: 头像URL
    """,
    responses={
        200: {"description": "个人信息更新成功"},
        401: {"description": "未授权"},
        404: {"description": "用户不存在"}
    }
)
def update_profile(
    profile_data: UpdateProfileRequest,
    current_user = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    update_data = UserUpdate(
        position=profile_data.position,
        phone=profile_data.phone,
        avatar=profile_data.avatar
    )
    updated_user = crud_user.update(db, current_user.id, update_data)
    if not updated_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )
    return UserResponse.model_validate(updated_user)


@router.post(
    "/me/change-password",
    response_model=MessageResponse,
    summary="修改密码",
    description="""
    修改当前用户的密码。
    
    **权限要求**: 需要登录
    
    **密码要求**:
    - 最少6位
    - 必须包含字母和数字
    - 新密码不能与旧密码相同
    """,
    responses={
        200: {"description": "密码修改成功"},
        400: {"description": "旧密码错误或新密码不符合要求"},
        401: {"description": "未授权"}
    }
)
def change_password(
    password_data: ChangePasswordRequest,
    current_user = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    if not verify_password(password_data.old_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="旧密码错误"
        )
    
    if password_data.old_password == password_data.new_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="新密码不能与旧密码相同"
        )
    
    update_data = UserUpdate(password=password_data.new_password)
    crud_user.update(db, current_user.id, update_data)
    
    return MessageResponse(message="密码修改成功")


@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="用户登出",
    description="""
    用户登出接口。
    
    **注意**: 由于使用JWT令牌，服务端不维护会话状态。
    客户端需要自行删除存储的令牌。
    """,
    responses={
        200: {"description": "登出成功"},
        401: {"description": "未授权"}
    }
)
def logout(current_user = Depends(get_current_active_user)):
    return MessageResponse(message="登出成功")
