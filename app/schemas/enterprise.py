from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class EnterpriseBase(BaseModel):
    name: str = Field(..., max_length=100, description="企业名称")
    description: Optional[str] = Field(None, description="企业描述")
    industry: str = Field(..., max_length=50, description="所属行业")
    scale: str = Field(..., max_length=20, description="企业规模")
    status: str = Field(default="active", description="企业状态")
    address: Optional[str] = Field(None, max_length=200, description="企业地址")
    contact_person: Optional[str] = Field(None, max_length=50, description="联系人")
    contact_phone: Optional[str] = Field(None, max_length=20, description="联系电话")
    contact_email: Optional[str] = Field(None, max_length=100, description="企业邮箱")
    website: Optional[str] = Field(None, max_length=200, description="企业网站")
    package_type: Optional[str] = Field(default="企业版", description="套餐类型")
    expiry_date: Optional[datetime] = Field(None, description="到期时间")

class EnterpriseCreate(EnterpriseBase):
    pass

class EnterpriseUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=100, description="企业名称")
    description: Optional[str] = Field(None, description="企业描述")
    industry: Optional[str] = Field(None, max_length=50, description="所属行业")
    scale: Optional[str] = Field(None, max_length=20, description="企业规模")
    status: Optional[str] = Field(None, description="企业状态")
    address: Optional[str] = Field(None, max_length=200, description="企业地址")
    contact_person: Optional[str] = Field(None, max_length=50, description="联系人")
    contact_phone: Optional[str] = Field(None, max_length=20, description="联系电话")
    contact_email: Optional[str] = Field(None, max_length=100, description="企业邮箱")
    website: Optional[str] = Field(None, max_length=200, description="企业网站")
    package_type: Optional[str] = Field(None, description="套餐类型")
    expiry_date: Optional[datetime] = Field(None, description="到期时间")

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
