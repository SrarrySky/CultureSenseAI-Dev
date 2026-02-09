from sqlalchemy import Column, Integer, String, DateTime, Boolean
from sqlalchemy.sql import func
from app.db.session import Base

class Enterprise(Base):
    """企业模型"""
    __tablename__ = "enterprises"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True, nullable=False)
    description = Column(String, nullable=True)
    industry = Column(String, nullable=False)
    scale = Column(String, nullable=False)  # 企业规模
    status = Column(String, default="active", nullable=False)  # 企业状态
    address = Column(String, nullable=True)  # 企业地址
    contact_person = Column(String, nullable=True)  # 联系人
    contact_phone = Column(String, nullable=True)  # 联系电话
    contact_email = Column(String, nullable=True)  # 企业邮箱
    website = Column(String, nullable=True)  # 企业网站
    package_type = Column(String, default="企业版", nullable=False)  # 套餐类型
    expiry_date = Column(DateTime, nullable=True)  # 到期时间
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

class User(Base):
    """用户模型"""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    enterprise_id = Column(Integer, index=True, nullable=False)
    is_admin = Column(Boolean, default=False, nullable=False)
    is_platform_admin = Column(Boolean, default=False, nullable=False)
    position = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
