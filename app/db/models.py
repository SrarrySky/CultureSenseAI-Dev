from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, ForeignKey, Enum as SQLEnum, Float, JSON, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.session import Base
import enum


class UserStatus(str, enum.Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"


class EnterpriseStatus(str, enum.Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"


class PackageType(str, enum.Enum):
    BASIC = "基础版"
    ENTERPRISE = "企业版"
    PREMIUM = "旗舰版"


class Enterprise(Base):
    __tablename__ = "enterprises"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, index=True, nullable=False)
    description = Column(Text, nullable=True)
    industry = Column(String(50), index=True, nullable=False)
    scale = Column(String(20), nullable=False)
    status = Column(String(20), default=EnterpriseStatus.ACTIVE.value, index=True, nullable=False)
    address = Column(String(200), nullable=True)
    contact_person = Column(String(50), nullable=True)
    contact_phone = Column(String(20), nullable=True)
    contact_email = Column(String(100), nullable=True)
    website = Column(String(200), nullable=True)
    package_type = Column(String(20), default=PackageType.ENTERPRISE.value, nullable=False)
    expiry_date = Column(DateTime(timezone=True), nullable=True)
    is_deleted = Column(Boolean, default=False, index=True, nullable=False)
    deleted_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    users = relationship("User", back_populates="enterprise", cascade="all, delete-orphan")
    dashboard = relationship("EnterpriseDashboard", back_populates="enterprise", uselist=False, cascade="all, delete-orphan")
    
    __table_args__ = (
        Index('ix_enterprises_industry_status', 'industry', 'status'),
    )


class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    enterprise_id = Column(Integer, ForeignKey("enterprises.id", ondelete="CASCADE"), index=True, nullable=True)
    is_admin = Column(Boolean, default=False, index=True, nullable=False)
    is_platform_admin = Column(Boolean, default=False, index=True, nullable=False)
    position = Column(String(50), nullable=False)
    status = Column(String(20), default=UserStatus.ACTIVE.value, index=True, nullable=False)
    phone = Column(String(20), nullable=True)
    avatar = Column(String(255), nullable=True)
    last_login_at = Column(DateTime(timezone=True), nullable=True)
    is_deleted = Column(Boolean, default=False, index=True, nullable=False)
    deleted_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    enterprise = relationship("Enterprise", back_populates="users")
    
    __table_args__ = (
        Index('ix_users_enterprise_status', 'enterprise_id', 'status'),
        Index('ix_users_is_admin_is_platform_admin', 'is_admin', 'is_platform_admin'),
    )


class AuditLog(Base):
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    action = Column(String(50), index=True, nullable=False)
    resource_type = Column(String(50), index=True, nullable=False)
    resource_id = Column(Integer, nullable=True)
    details = Column(Text, nullable=True)
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    
    user = relationship("User", foreign_keys=[user_id])
    
    __table_args__ = (
        Index('ix_audit_logs_user_action', 'user_id', 'action'),
        Index('ix_audit_logs_resource', 'resource_type', 'resource_id'),
    )


class SystemConfig(Base):
    __tablename__ = "system_configs"
    
    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(100), unique=True, index=True, nullable=False)
    value = Column(Text, nullable=True)
    description = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class ZhipuApiLog(Base):
    __tablename__ = "zhipu_api_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    enterprise_id = Column(Integer, ForeignKey("enterprises.id", ondelete="SET NULL"), nullable=True, index=True)
    api_type = Column(String(50), index=True, nullable=False)
    model = Column(String(50), index=True, nullable=False)
    request_content = Column(Text, nullable=True)
    response_content = Column(Text, nullable=True)
    prompt_tokens = Column(Integer, nullable=True)
    completion_tokens = Column(Integer, nullable=True)
    total_tokens = Column(Integer, nullable=True)
    request_id = Column(String(100), nullable=True)
    status = Column(String(20), default="success", index=True, nullable=False)
    error_message = Column(Text, nullable=True)
    duration_ms = Column(Integer, nullable=True)
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    
    user = relationship("User", foreign_keys=[user_id])
    enterprise = relationship("Enterprise", foreign_keys=[enterprise_id])
    
    __table_args__ = (
        Index('ix_zhipu_api_logs_enterprise_created', 'enterprise_id', 'created_at'),
        Index('ix_zhipu_api_logs_user_api_type', 'user_id', 'api_type'),
    )


class EnterpriseDashboard(Base):
    __tablename__ = "enterprise_dashboards"
    
    id = Column(Integer, primary_key=True, index=True)
    enterprise_id = Column(Integer, ForeignKey("enterprises.id", ondelete="CASCADE"), unique=True, index=True, nullable=False)
    
    total_impressions = Column(Float, default=24500000.0)
    impressions_change = Column(Float, default=12.5)
    avg_ctr = Column(Float, default=3.2)
    ctr_change = Column(Float, default=-0.4)
    est_gmv = Column(Float, default=842000.0)
    gmv_change = Column(Float, default=8.2)
    risk_intercepted = Column(Integer, default=15)
    
    traffic_trend = Column(JSON, default=list)
    category_sales = Column(JSON, default=list)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    enterprise = relationship("Enterprise", back_populates="dashboard")
