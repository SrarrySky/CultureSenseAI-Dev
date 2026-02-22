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
    tickets = relationship("Ticket", back_populates="enterprise", foreign_keys="Ticket.enterprise_id")
    live_sessions = relationship("LiveSupportSession", back_populates="enterprise", foreign_keys="LiveSupportSession.enterprise_id")
    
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
    expert_profile = relationship("Expert", back_populates="user", uselist=False, foreign_keys="Expert.user_id")
    tickets = relationship("Ticket", back_populates="user", foreign_keys="Ticket.user_id")
    ticket_messages = relationship("TicketMessage", back_populates="sender", foreign_keys="TicketMessage.sender_id")
    live_sessions = relationship("LiveSupportSession", back_populates="user", foreign_keys="LiveSupportSession.user_id")
    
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


class TicketStatus(str, enum.Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    WAITING = "waiting"
    RESOLVED = "resolved"
    CLOSED = "closed"


class TicketPriority(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class TicketCategory(str, enum.Enum):
    TECHNICAL = "technical"
    BUSINESS = "business"
    FEATURE = "feature"
    COMPLAINT = "complaint"
    CONSULTATION = "consultation"
    OTHER = "other"


class Ticket(Base):
    __tablename__ = "tickets"
    
    id = Column(Integer, primary_key=True, index=True)
    ticket_no = Column(String(20), unique=True, index=True, nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    category = Column(String(20), index=True, nullable=False)
    priority = Column(String(20), default=TicketPriority.MEDIUM.value, index=True, nullable=False)
    status = Column(String(20), default=TicketStatus.OPEN.value, index=True, nullable=False)
    
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    enterprise_id = Column(Integer, ForeignKey("enterprises.id", ondelete="CASCADE"), index=True, nullable=False)
    assigned_expert_id = Column(Integer, ForeignKey("experts.id", ondelete="SET NULL"), index=True, nullable=True)
    
    attachments = Column(JSON, default=list)
    tags = Column(JSON, default=list)
    
    first_response_at = Column(DateTime(timezone=True), nullable=True)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    closed_at = Column(DateTime(timezone=True), nullable=True)
    
    satisfaction_rating = Column(Integer, nullable=True)
    satisfaction_comment = Column(Text, nullable=True)
    
    is_deleted = Column(Boolean, default=False, index=True, nullable=False)
    deleted_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    user = relationship("User", back_populates="tickets", foreign_keys=[user_id])
    enterprise = relationship("Enterprise", back_populates="tickets", foreign_keys=[enterprise_id])
    assigned_expert = relationship("Expert", back_populates="assigned_tickets", foreign_keys=[assigned_expert_id])
    messages = relationship("TicketMessage", back_populates="ticket", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index('ix_tickets_enterprise_status', 'enterprise_id', 'status'),
        Index('ix_tickets_user_status', 'user_id', 'status'),
        Index('ix_tickets_expert_status', 'assigned_expert_id', 'status'),
        Index('ix_tickets_priority_created', 'priority', 'created_at'),
    )


class TicketMessage(Base):
    __tablename__ = "ticket_messages"
    
    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(Integer, ForeignKey("tickets.id", ondelete="CASCADE"), index=True, nullable=False)
    sender_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    sender_type = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    attachments = Column(JSON, default=list)
    is_internal = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    
    ticket = relationship("Ticket", back_populates="messages")
    sender = relationship("User", back_populates="ticket_messages", foreign_keys=[sender_id])
    
    __table_args__ = (
        Index('ix_ticket_messages_ticket_created', 'ticket_id', 'created_at'),
    )


class ExpertStatus(str, enum.Enum):
    ONLINE = "online"
    BUSY = "busy"
    OFFLINE = "offline"
    AWAY = "away"


class ExpertSpecialty(str, enum.Enum):
    TECHNICAL = "technical"
    BUSINESS = "business"
    COMPLIANCE = "compliance"
    HR = "hr"
    FINANCE = "finance"
    GENERAL = "general"


class Expert(Base):
    __tablename__ = "experts"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True, nullable=False)
    name = Column(String(50), nullable=False)
    title = Column(String(100), nullable=False)
    specialties = Column(JSON, default=list)
    bio = Column(Text, nullable=True)
    avatar = Column(String(255), nullable=True)
    status = Column(String(20), default=ExpertStatus.OFFLINE.value, index=True, nullable=False)
    
    max_concurrent_sessions = Column(Integer, default=5, nullable=False)
    current_sessions = Column(Integer, default=0, nullable=False)
    
    total_tickets_resolved = Column(Integer, default=0, nullable=False)
    avg_rating = Column(Float, default=0.0, nullable=True)
    total_ratings = Column(Integer, default=0, nullable=False)
    
    avg_response_time_minutes = Column(Float, default=0.0, nullable=True)
    
    is_active = Column(Boolean, default=True, index=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    user = relationship("User", back_populates="expert_profile", foreign_keys=[user_id])
    assigned_tickets = relationship("Ticket", back_populates="assigned_expert", foreign_keys="Ticket.assigned_expert_id")
    live_sessions = relationship("LiveSupportSession", back_populates="expert", foreign_keys="LiveSupportSession.expert_id")
    
    __table_args__ = (
        Index('ix_experts_status_active', 'status', 'is_active'),
    )


class LiveSupportSessionStatus(str, enum.Enum):
    WAITING = "waiting"
    ACTIVE = "active"
    ENDED = "ended"
    TIMEOUT = "timeout"


class LiveSupportSession(Base):
    __tablename__ = "live_support_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    session_no = Column(String(20), unique=True, index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    enterprise_id = Column(Integer, ForeignKey("enterprises.id", ondelete="CASCADE"), index=True, nullable=False)
    expert_id = Column(Integer, ForeignKey("experts.id", ondelete="SET NULL"), index=True, nullable=True)
    
    status = Column(String(20), default=LiveSupportSessionStatus.WAITING.value, index=True, nullable=False)
    subject = Column(String(200), nullable=True)
    category = Column(String(20), index=True, nullable=True)
    
    started_at = Column(DateTime(timezone=True), nullable=True)
    ended_at = Column(DateTime(timezone=True), nullable=True)
    duration_seconds = Column(Integer, nullable=True)
    
    satisfaction_rating = Column(Integer, nullable=True)
    satisfaction_comment = Column(Text, nullable=True)
    
    user_feedback = Column(Text, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    user = relationship("User", back_populates="live_sessions", foreign_keys=[user_id])
    enterprise = relationship("Enterprise", back_populates="live_sessions", foreign_keys=[enterprise_id])
    expert = relationship("Expert", back_populates="live_sessions", foreign_keys=[expert_id])
    messages = relationship("LiveSupportMessage", back_populates="session", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index('ix_live_sessions_user_status', 'user_id', 'status'),
        Index('ix_live_sessions_expert_status', 'expert_id', 'status'),
        Index('ix_live_sessions_enterprise_created', 'enterprise_id', 'created_at'),
    )


class LiveSupportMessage(Base):
    __tablename__ = "live_support_messages"
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("live_support_sessions.id", ondelete="CASCADE"), index=True, nullable=False)
    sender_id = Column(Integer, index=True, nullable=False)
    sender_type = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    message_type = Column(String(20), default="text", nullable=False)
    attachments = Column(JSON, default=list)
    is_read = Column(Boolean, default=False, index=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    
    session = relationship("LiveSupportSession", back_populates="messages")
    
    __table_args__ = (
        Index('ix_live_messages_session_created', 'session_id', 'created_at'),
    )


class ExpertEnterprisePairing(Base):
    __tablename__ = "expert_enterprise_pairings"
    
    id = Column(Integer, primary_key=True, index=True)
    expert_id = Column(Integer, ForeignKey("experts.id", ondelete="CASCADE"), index=True, nullable=False)
    enterprise_id = Column(Integer, ForeignKey("enterprises.id", ondelete="CASCADE"), index=True, nullable=False)
    status = Column(String(20), default="active", index=True, nullable=False)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    expert = relationship("Expert", backref="enterprise_pairings")
    enterprise = relationship("Enterprise", backref="expert_pairings")
    
    __table_args__ = (
        Index('ix_pairing_expert_enterprise', 'expert_id', 'enterprise_id', unique=True),
    )
