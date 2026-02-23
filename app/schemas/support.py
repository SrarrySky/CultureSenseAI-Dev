from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
from datetime import datetime
from enum import Enum


class ExpertStatus(str, Enum):
    ONLINE = "online"
    BUSY = "busy"
    OFFLINE = "offline"
    AWAY = "away"


class ExpertSpecialty(str, Enum):
    TECHNICAL = "technical"
    BUSINESS = "business"
    COMPLIANCE = "compliance"
    HR = "hr"
    FINANCE = "finance"
    GENERAL = "general"


class ExpertBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=50, description="专家姓名")
    title: str = Field(..., min_length=2, max_length=100, description="专家职称")
    specialties: List[str] = Field(default=[], description="专业领域")
    bio: Optional[str] = Field(None, max_length=500, description="个人简介")
    avatar: Optional[str] = Field(None, max_length=255, description="头像URL")


class ExpertCreate(ExpertBase):
    user_id: int = Field(..., description="关联用户ID")
    max_concurrent_sessions: int = Field(default=5, ge=1, le=20, description="最大并发会话数")


class ExpertUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=50, description="专家姓名")
    title: Optional[str] = Field(None, min_length=2, max_length=100, description="专家职称")
    specialties: Optional[List[str]] = Field(None, description="专业领域")
    bio: Optional[str] = Field(None, max_length=500, description="个人简介")
    avatar: Optional[str] = Field(None, max_length=255, description="头像URL")
    status: Optional[ExpertStatus] = Field(None, description="在线状态")
    max_concurrent_sessions: Optional[int] = Field(None, ge=1, le=20, description="最大并发会话数")
    is_active: Optional[bool] = Field(None, description="是否激活")


class ExpertResponse(BaseModel):
    id: int
    user_id: int
    name: str
    title: str
    specialties: List[str]
    bio: Optional[str] = None
    avatar: Optional[str] = None
    status: str
    max_concurrent_sessions: int
    current_sessions: int
    total_tickets_resolved: int
    avg_rating: Optional[float] = None
    total_ratings: int
    avg_response_time_minutes: Optional[float] = None
    is_active: bool
    assigned_enterprises_count: int = 0
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ExpertListResponse(BaseModel):
    items: List[ExpertResponse]
    total: int
    page: int
    page_size: int


class LiveSupportSessionStatus(str, Enum):
    WAITING = "waiting"
    ACTIVE = "active"
    ENDED = "ended"
    TIMEOUT = "timeout"


class LiveSupportSessionBase(BaseModel):
    subject: Optional[str] = Field(None, max_length=200, description="会话主题")
    category: Optional[str] = Field(None, max_length=50, description="问题类别")


class LiveSupportSessionCreate(LiveSupportSessionBase):
    pass


class LiveSupportMessageBase(BaseModel):
    content: str = Field(..., min_length=1, description="消息内容")
    message_type: str = Field(default="text", description="消息类型")
    attachments: Optional[List[str]] = Field(default=[], description="附件列表")


class LiveSupportMessageCreate(LiveSupportMessageBase):
    pass


class LiveSupportMessageResponse(LiveSupportMessageBase):
    id: int
    session_id: int
    sender_id: int
    sender_type: str
    sender_name: str
    is_read: bool
    created_at: datetime

    class Config:
        from_attributes = True


class LiveSupportSessionResponse(BaseModel):
    id: int
    session_no: str
    user_id: int
    user_name: str
    enterprise_id: int
    enterprise_name: str
    expert_id: Optional[int] = None
    expert_name: Optional[str] = None
    status: str
    subject: Optional[str] = None
    category: Optional[str] = None
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    duration_seconds: Optional[int] = None
    satisfaction_rating: Optional[int] = None
    satisfaction_comment: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class LiveSupportSessionDetailResponse(LiveSupportSessionResponse):
    messages: List[LiveSupportMessageResponse] = []


class LiveSupportSessionListResponse(BaseModel):
    items: List[LiveSupportSessionResponse]
    total: int
    page: int
    page_size: int


class WaitingQueueResponse(BaseModel):
    position: int
    estimated_wait_minutes: int
    available_experts: int
    total_waiting: int
