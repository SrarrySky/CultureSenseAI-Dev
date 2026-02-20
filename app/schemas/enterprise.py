import re
from pydantic import BaseModel, Field, EmailStr, field_validator
from typing import Optional
from datetime import datetime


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


def validate_email(value: Optional[str]) -> Optional[str]:
    if value is None:
        return value
    email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    if not re.match(email_pattern, value):
        raise ValueError('请输入有效的邮箱地址')
    return value


class EnterpriseBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, description="企业名称")
    description: Optional[str] = Field(None, max_length=1000, description="企业描述")
    industry: str = Field(..., min_length=1, max_length=50, description="所属行业")
    scale: str = Field(..., min_length=1, max_length=20, description="企业规模")
    status: str = Field(default="active", description="企业状态")
    address: Optional[str] = Field(None, max_length=200, description="企业地址")
    contact_person: Optional[str] = Field(None, max_length=50, description="联系人")
    contact_phone: Optional[str] = Field(None, max_length=20, description="联系电话")
    contact_email: Optional[str] = Field(None, max_length=100, description="企业邮箱")
    website: Optional[str] = Field(None, max_length=200, description="企业网站")
    package_type: Optional[str] = Field(default="企业版", description="套餐类型")
    expiry_date: Optional[datetime] = Field(None, description="到期时间")

    @field_validator('status')
    @classmethod
    def validate_status(cls, v):
        allowed_statuses = ['active', 'inactive', 'suspended']
        if v not in allowed_statuses:
            raise ValueError(f'状态必须是以下值之一: {", ".join(allowed_statuses)}')
        return v
    
    @field_validator('scale')
    @classmethod
    def validate_scale(cls, v):
        allowed_scales = ['1-50', '51-200', '201-500', '501-1000', '1000+']
        if v not in allowed_scales:
            raise ValueError(f'企业规模必须是以下值之一: {", ".join(allowed_scales)}')
        return v
    
    @field_validator('package_type')
    @classmethod
    def validate_package_type(cls, v):
        if v is not None:
            allowed_types = ['基础版', '企业版', '旗舰版']
            if v not in allowed_types:
                raise ValueError(f'套餐类型必须是以下值之一: {", ".join(allowed_types)}')
        return v
    
    @field_validator('contact_phone')
    @classmethod
    def validate_phone_format(cls, v):
        return validate_phone(v)
    
    @field_validator('contact_email')
    @classmethod
    def validate_email_format(cls, v):
        return validate_email(v)
    
    @field_validator('website')
    @classmethod
    def validate_website_format(cls, v):
        return validate_website(v)


class EnterpriseCreate(EnterpriseBase):
    pass


class EnterpriseUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100, description="企业名称")
    description: Optional[str] = Field(None, max_length=1000, description="企业描述")
    industry: Optional[str] = Field(None, min_length=1, max_length=50, description="所属行业")
    scale: Optional[str] = Field(None, min_length=1, max_length=20, description="企业规模")
    status: Optional[str] = Field(None, description="企业状态")
    address: Optional[str] = Field(None, max_length=200, description="企业地址")
    contact_person: Optional[str] = Field(None, max_length=50, description="联系人")
    contact_phone: Optional[str] = Field(None, max_length=20, description="联系电话")
    contact_email: Optional[str] = Field(None, max_length=100, description="企业邮箱")
    website: Optional[str] = Field(None, max_length=200, description="企业网站")
    package_type: Optional[str] = Field(None, description="套餐类型")
    expiry_date: Optional[datetime] = Field(None, description="到期时间")

    @field_validator('status')
    @classmethod
    def validate_status(cls, v):
        if v is not None:
            allowed_statuses = ['active', 'inactive', 'suspended']
            if v not in allowed_statuses:
                raise ValueError(f'状态必须是以下值之一: {", ".join(allowed_statuses)}')
        return v
    
    @field_validator('scale')
    @classmethod
    def validate_scale(cls, v):
        if v is not None:
            allowed_scales = ['1-50', '51-200', '201-500', '501-1000', '1000+']
            if v not in allowed_scales:
                raise ValueError(f'企业规模必须是以下值之一: {", ".join(allowed_scales)}')
        return v
    
    @field_validator('package_type')
    @classmethod
    def validate_package_type(cls, v):
        if v is not None:
            allowed_types = ['基础版', '企业版', '旗舰版']
            if v not in allowed_types:
                raise ValueError(f'套餐类型必须是以下值之一: {", ".join(allowed_types)}')
        return v
    
    @field_validator('contact_phone')
    @classmethod
    def validate_phone_format(cls, v):
        return validate_phone(v)
    
    @field_validator('contact_email')
    @classmethod
    def validate_email_format(cls, v):
        return validate_email(v)
    
    @field_validator('website')
    @classmethod
    def validate_website_format(cls, v):
        return validate_website(v)


class EnterpriseResponse(EnterpriseBase):
    id: int = Field(..., description="企业ID")
    created_at: datetime = Field(..., description="创建时间")
    updated_at: datetime = Field(..., description="更新时间")

    class Config:
        from_attributes = True


class EnterpriseListResponse(BaseModel):
    items: list[EnterpriseResponse]
    total: int
    page: int
    page_size: int


class EnterpriseStats(BaseModel):
    total: int
    active: int
    inactive: int
    by_industry: dict
    by_scale: dict
