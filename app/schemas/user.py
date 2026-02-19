from pydantic import BaseModel, Field, EmailStr
from typing import Optional
from datetime import datetime

class UserBase(BaseModel):
    username: str = Field(..., min_length=2, max_length=50, description="用户名")
    email: EmailStr = Field(..., description="邮箱")
    enterprise_id: Optional[int] = Field(None, description="企业ID")
    is_admin: bool = Field(False, description="是否为企业管理员")
    is_platform_admin: bool = Field(False, description="是否为平台管理员")
    position: str = Field(..., max_length=50, description="职级")
    status: str = Field("active", description="用户状态")
    phone: Optional[str] = Field(None, max_length=20, description="手机号")

class UserCreate(UserBase):
    password: str = Field(..., min_length=6, max_length=100, description="密码")

class UserLogin(BaseModel):
    username: str = Field(..., description="用户名")
    password: str = Field(..., description="密码")

class UserUpdate(BaseModel):
    username: Optional[str] = Field(None, min_length=2, max_length=50, description="用户名")
    email: Optional[EmailStr] = Field(None, description="邮箱")
    password: Optional[str] = Field(None, min_length=6, max_length=100, description="密码")
    enterprise_id: Optional[int] = Field(None, description="企业ID")
    is_admin: Optional[bool] = Field(None, description="是否为企业管理员")
    is_platform_admin: Optional[bool] = Field(None, description="是否为平台管理员")
    position: Optional[str] = Field(None, max_length=50, description="职级")
    status: Optional[str] = Field(None, description="用户状态")
    phone: Optional[str] = Field(None, max_length=20, description="手机号")

class UserResponse(BaseModel):
    id: int = Field(..., description="用户ID")
    username: str = Field(..., description="用户名")
    email: str = Field(..., description="邮箱")
    enterprise_id: Optional[int] = Field(None, description="企业ID")
    is_admin: bool = Field(..., description="是否为企业管理员")
    is_platform_admin: bool = Field(..., description="是否为平台管理员")
    position: str = Field(..., description="职级")
    status: str = Field(..., description="用户状态")
    phone: Optional[str] = Field(None, description="手机号")
    avatar: Optional[str] = Field(None, description="头像")
    last_login_at: Optional[datetime] = Field(None, description="最后登录时间")
    created_at: datetime = Field(..., description="创建时间")
    updated_at: datetime = Field(..., description="更新时间")

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str = Field(..., description="访问令牌")
    token_type: str = Field(default="bearer", description="令牌类型")
    expires_in: int = Field(..., description="过期时间(秒)")

class TokenData(BaseModel):
    username: Optional[str] = Field(None, description="用户名")
    user_id: Optional[int] = Field(None, description="用户ID")
    enterprise_id: Optional[int] = Field(None, description="企业ID")
    is_admin: Optional[bool] = Field(None, description="是否为企业管理员")
    is_platform_admin: Optional[bool] = Field(None, description="是否为平台管理员")

class UserListResponse(BaseModel):
    items: list[UserResponse]
    total: int
    page: int
    page_size: int
