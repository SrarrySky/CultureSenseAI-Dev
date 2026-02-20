import re
from pydantic import BaseModel, Field, EmailStr, field_validator
from typing import Optional
from datetime import datetime


def validate_username(value: str) -> str:
    if not re.match(r'^[a-zA-Z0-9_]+$', value):
        raise ValueError('用户名只能包含字母、数字和下划线')
    return value


def validate_password_strength(value: str) -> str:
    if len(value) < 6:
        raise ValueError('密码长度至少6位')
    if not re.search(r'[a-zA-Z]', value):
        raise ValueError('密码必须包含至少一个字母')
    if not re.search(r'[0-9]', value):
        raise ValueError('密码必须包含至少一个数字')
    return value


def validate_phone(value: Optional[str]) -> Optional[str]:
    if value is None:
        return value
    if not re.match(r'^\+?[\d\s-]{6,20}$', value):
        raise ValueError('请输入有效的手机号码')
    return value


def validate_website(value: Optional[str]) -> Optional[str]:
    if value is None:
        return value
    if not re.match(r'^https?://', value):
        raise ValueError('网站地址必须以 http:// 或 https:// 开头')
    return value


class UserBase(BaseModel):
    username: str = Field(..., min_length=2, max_length=50, description="用户名")
    email: EmailStr = Field(..., description="邮箱")
    enterprise_id: Optional[int] = Field(None, description="企业ID")
    is_admin: bool = Field(False, description="是否为企业管理员")
    is_platform_admin: bool = Field(False, description="是否为平台管理员")
    position: str = Field(..., min_length=1, max_length=50, description="职级")
    status: str = Field("active", description="用户状态")
    phone: Optional[str] = Field(None, max_length=20, description="手机号")

    @field_validator('username')
    @classmethod
    def validate_username_format(cls, v):
        return validate_username(v)
    
    @field_validator('phone')
    @classmethod
    def validate_phone_format(cls, v):
        return validate_phone(v)
    
    @field_validator('status')
    @classmethod
    def validate_status(cls, v):
        allowed_statuses = ['active', 'inactive', 'suspended']
        if v not in allowed_statuses:
            raise ValueError(f'状态必须是以下值之一: {", ".join(allowed_statuses)}')
        return v


class UserCreate(UserBase):
    password: str = Field(..., min_length=6, max_length=100, description="密码")

    @field_validator('password')
    @classmethod
    def validate_password(cls, v):
        return validate_password_strength(v)


class UserLogin(BaseModel):
    username: str = Field(..., min_length=1, description="用户名")
    password: str = Field(..., min_length=1, description="密码")


class UserUpdate(BaseModel):
    username: Optional[str] = Field(None, min_length=2, max_length=50, description="用户名")
    email: Optional[EmailStr] = Field(None, description="邮箱")
    password: Optional[str] = Field(None, min_length=6, max_length=100, description="密码")
    enterprise_id: Optional[int] = Field(None, description="企业ID")
    is_admin: Optional[bool] = Field(None, description="是否为企业管理员")
    is_platform_admin: Optional[bool] = Field(None, description="是否为平台管理员")
    position: Optional[str] = Field(None, min_length=1, max_length=50, description="职级")
    status: Optional[str] = Field(None, description="用户状态")
    phone: Optional[str] = Field(None, max_length=20, description="手机号")

    @field_validator('username')
    @classmethod
    def validate_username_format(cls, v):
        if v is not None:
            return validate_username(v)
        return v
    
    @field_validator('password')
    @classmethod
    def validate_password_strength_if_provided(cls, v):
        if v is not None:
            return validate_password_strength(v)
        return v
    
    @field_validator('phone')
    @classmethod
    def validate_phone_format(cls, v):
        return validate_phone(v)
    
    @field_validator('status')
    @classmethod
    def validate_status(cls, v):
        if v is not None:
            allowed_statuses = ['active', 'inactive', 'suspended']
            if v not in allowed_statuses:
                raise ValueError(f'状态必须是以下值之一: {", ".join(allowed_statuses)}')
        return v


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
