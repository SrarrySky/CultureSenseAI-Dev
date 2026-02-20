from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
from datetime import datetime
from enum import Enum


class TicketStatus(str, Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    WAITING = "waiting"
    RESOLVED = "resolved"
    CLOSED = "closed"


class TicketPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class TicketCategory(str, Enum):
    TECHNICAL = "technical"
    BUSINESS = "business"
    FEATURE = "feature"
    COMPLAINT = "complaint"
    CONSULTATION = "consultation"
    OTHER = "other"


class TicketBase(BaseModel):
    title: str = Field(..., min_length=5, max_length=200, description="工单标题")
    description: str = Field(..., min_length=10, description="工单描述")
    category: TicketCategory = Field(..., description="工单类别")
    priority: TicketPriority = Field(default=TicketPriority.MEDIUM, description="优先级")
    attachments: Optional[List[str]] = Field(default=[], description="附件列表")
    tags: Optional[List[str]] = Field(default=[], description="标签")


class TicketCreate(TicketBase):
    pass


class TicketUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=5, max_length=200, description="工单标题")
    description: Optional[str] = Field(None, min_length=10, description="工单描述")
    category: Optional[TicketCategory] = Field(None, description="工单类别")
    priority: Optional[TicketPriority] = Field(None, description="优先级")
    status: Optional[TicketStatus] = Field(None, description="状态")
    assigned_expert_id: Optional[int] = Field(None, description="指派专家ID")
    tags: Optional[List[str]] = Field(None, description="标签")


class TicketMessageBase(BaseModel):
    content: str = Field(..., min_length=1, description="消息内容")
    attachments: Optional[List[str]] = Field(default=[], description="附件列表")
    is_internal: bool = Field(default=False, description="是否内部备注")


class TicketMessageCreate(TicketMessageBase):
    pass


class TicketMessageResponse(TicketMessageBase):
    id: int
    ticket_id: int
    sender_id: int
    sender_type: str
    sender_name: str
    created_at: datetime

    class Config:
        from_attributes = True


class TicketResponse(BaseModel):
    id: int
    ticket_no: str
    title: str
    description: str
    category: str
    priority: str
    status: str
    user_id: int
    user_name: str
    enterprise_id: int
    enterprise_name: str
    assigned_expert_id: Optional[int] = None
    assigned_expert_name: Optional[str] = None
    attachments: List[str]
    tags: List[str]
    first_response_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    closed_at: Optional[datetime] = None
    satisfaction_rating: Optional[int] = None
    satisfaction_comment: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class TicketDetailResponse(TicketResponse):
    messages: List[TicketMessageResponse] = []


class TicketListResponse(BaseModel):
    items: List[TicketResponse]
    total: int
    page: int
    page_size: int


class TicketStatsResponse(BaseModel):
    total: int
    open: int
    in_progress: int
    waiting: int
    resolved: int
    closed: int
    by_priority: dict
    by_category: dict
    avg_response_time_hours: Optional[float] = None
    avg_resolution_time_hours: Optional[float] = None


class SatisfactionRating(BaseModel):
    rating: int = Field(..., ge=1, le=5, description="满意度评分 1-5")
    comment: Optional[str] = Field(None, max_length=500, description="评价内容")
