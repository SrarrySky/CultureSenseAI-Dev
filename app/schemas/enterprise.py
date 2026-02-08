from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class EnterpriseBase(BaseModel):
    """企业基础模型"""
    name: str = Field(..., description="企业名称")
    description: Optional[str] = Field(None, description="企业描述")
    industry: str = Field(..., description="所属行业")
    scale: str = Field(..., description="企业规模")
    status: str = Field(default="active", description="企业状态")
    address: Optional[str] = Field(None, description="企业地址")
    contact_person: Optional[str] = Field(None, description="联系人")
    contact_phone: Optional[str] = Field(None, description="联系电话")
    contact_email: Optional[str] = Field(None, description="企业邮箱")
    website: Optional[str] = Field(None, description="企业网站")
    package_type: Optional[str] = Field(default="企业版", description="套餐类型")
    expiry_date: Optional[datetime] = Field(None, description="到期时间")

class EnterpriseCreate(EnterpriseBase):
    """企业创建模型"""
    pass

class EnterpriseUpdate(BaseModel):
    """企业更新模型"""
    name: Optional[str] = Field(None, description="企业名称")
    description: Optional[str] = Field(None, description="企业描述")
    industry: Optional[str] = Field(None, description="所属行业")
    scale: Optional[str] = Field(None, description="企业规模")
    status: Optional[str] = Field(None, description="企业状态")
    address: Optional[str] = Field(None, description="企业地址")
    contact_person: Optional[str] = Field(None, description="联系人")
    contact_phone: Optional[str] = Field(None, description="联系电话")
    contact_email: Optional[str] = Field(None, description="企业邮箱")
    website: Optional[str] = Field(None, description="企业网站")
    package_type: Optional[str] = Field(None, description="套餐类型")
    expiry_date: Optional[datetime] = Field(None, description="到期时间")

class EnterpriseResponse(EnterpriseBase):
    """企业响应模型"""
    id: int = Field(..., description="企业ID")
    created_at: datetime = Field(..., description="创建时间")
    updated_at: datetime = Field(..., description="更新时间")

    class Config:
        from_attributes = True
