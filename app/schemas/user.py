from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class UserBase(BaseModel):
    """用户基础模型"""
    username: str = Field(..., description="用户名")
    email: Optional[str] = Field(None, description="邮箱")
    enterprise_id: int = Field(..., description="企业ID")
    is_admin: bool = Field(False, description="是否为企业管理员")
    is_platform_admin: bool = Field(False, description="是否为平台管理员")
    position: str = Field(..., description="职级")

class UserCreate(UserBase):
    """用户创建模型"""
    password: str = Field(..., description="密码")

class UserLogin(BaseModel):
    """用户登录模型"""
    username: str = Field(..., description="用户名")
    password: str = Field(..., description="密码")

class UserUpdate(BaseModel):
    """用户更新模型"""
    username: Optional[str] = Field(None, description="用户名")
    email: Optional[str] = Field(None, description="邮箱")
    password: Optional[str] = Field(None, description="密码")
    enterprise_id: Optional[int] = Field(None, description="企业ID")
    is_admin: Optional[bool] = Field(None, description="是否为企业管理员")
    is_platform_admin: Optional[bool] = Field(None, description="是否为平台管理员")
    position: Optional[str] = Field(None, description="职级")

class UserResponse(UserBase):
    """用户响应模型"""
    id: int = Field(..., description="用户ID")
    created_at: datetime = Field(..., description="创建时间")
    updated_at: datetime = Field(..., description="更新时间")

    class Config:
        from_attributes = True

class Token(BaseModel):
    """令牌模型"""
    access_token: str = Field(..., description="访问令牌")
    token_type: str = Field(..., description="令牌类型")

class TokenData(BaseModel):
    """令牌数据模型"""
    username: Optional[str] = Field(None, description="用户名")
    enterprise_id: Optional[int] = Field(None, description="企业ID")
    is_admin: Optional[bool] = Field(None, description="是否为企业管理员")
    is_platform_admin: Optional[bool] = Field(None, description="是否为平台管理员")
