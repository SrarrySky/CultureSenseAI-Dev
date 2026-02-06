from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from datetime import timedelta
from app.api.deps import get_current_active_user, create_access_token, ACCESS_TOKEN_EXPIRE_MINUTES
from app.schemas.user import UserResponse, Token

router = APIRouter()

@router.post("/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends()):
    """用户登录端点"""
    # 为了演示，我们使用硬编码的用户名和密码
    # 在生产环境中，应该从数据库中验证用户信息
    if form_data.username != "admin" or form_data.password != "admin123":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # 创建访问令牌，包含企业相关信息
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={
            "sub": form_data.username,
            "enterprise_id": 1,
            "is_admin": True
        }, 
        expires_delta=access_token_expires
    )
    
    return {"access_token": access_token, "token_type": "bearer"}

@router.get("/users/me", response_model=UserResponse)
def read_users_me(current_user: dict = Depends(get_current_active_user)):
    """获取当前用户信息"""
    # 为了演示，我们返回硬编码的用户信息
    # 在生产环境中，应该从数据库中获取用户信息
    return {
        "id": 1,
        "username": current_user["username"],
        "email": "admin@example.com",
        "enterprise_id": current_user.get("enterprise_id", 1),
        "is_admin": current_user.get("is_admin", True),
        "position": "企业管理员",
        "created_at": "2024-01-01T00:00:00",
        "updated_at": "2024-01-01T00:00:00"
    }

@router.get("/users")
def get_users():
    """获取用户列表（示例）"""
    return {
        "users": [
            {
                "id": 1,
                "username": "admin",
                "email": "admin@example.com",
                "enterprise_id": 1,
                "is_admin": True,
                "position": "企业管理员"
            }
        ]
    }

@router.post("/users")
def create_user():
    """创建用户（示例）"""
    return {"message": "User created"}
