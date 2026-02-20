from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import Optional
from app.db.session import get_db
from app.db.models import User
from app.db.crud import (
    crud_ticket, crud_ticket_message, crud_expert,
    crud_live_support_session, crud_live_support_message
)
from app.api.deps import get_current_active_user
from app.schemas.ticket import (
    TicketCreate, TicketUpdate, TicketResponse, TicketDetailResponse,
    TicketListResponse, TicketMessageCreate, TicketMessageResponse,
    TicketStatsResponse, SatisfactionRating
)
from app.schemas.support import (
    LiveSupportSessionCreate, LiveSupportSessionResponse,
    LiveSupportSessionDetailResponse, LiveSupportSessionListResponse,
    LiveSupportMessageCreate, LiveSupportMessageResponse,
    WaitingQueueResponse
)

router = APIRouter()


def build_ticket_response(ticket, db) -> TicketResponse:
    user = db.query(User).filter(User.id == ticket.user_id).first()
    expert_name = None
    if ticket.assigned_expert_id:
        expert = crud_expert.get(db, ticket.assigned_expert_id)
        expert_name = expert.name if expert else None
    
    return TicketResponse(
        id=ticket.id,
        ticket_no=ticket.ticket_no,
        title=ticket.title,
        description=ticket.description,
        category=ticket.category,
        priority=ticket.priority,
        status=ticket.status,
        user_id=ticket.user_id,
        user_name=user.username if user else "Unknown",
        enterprise_id=ticket.enterprise_id,
        enterprise_name=user.enterprise.name if user and user.enterprise else "Unknown",
        assigned_expert_id=ticket.assigned_expert_id,
        assigned_expert_name=expert_name,
        attachments=ticket.attachments or [],
        tags=ticket.tags or [],
        first_response_at=ticket.first_response_at,
        resolved_at=ticket.resolved_at,
        closed_at=ticket.closed_at,
        satisfaction_rating=ticket.satisfaction_rating,
        satisfaction_comment=ticket.satisfaction_comment,
        created_at=ticket.created_at,
        updated_at=ticket.updated_at
    )


@router.post(
    "/",
    response_model=TicketResponse,
    status_code=status.HTTP_201_CREATED,
    summary="创建工单",
    description="创建新的支持工单"
)
def create_ticket(
    ticket: TicketCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    db_ticket = crud_ticket.create(
        db, ticket=ticket, user_id=current_user.id, enterprise_id=current_user.enterprise_id
    )
    return build_ticket_response(db_ticket, db)


@router.get(
    "/",
    response_model=TicketListResponse,
    summary="获取工单列表",
    description="获取当前用户的工单列表"
)
def get_tickets(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    status: Optional[str] = None,
    priority: Optional[str] = None,
    category: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    skip = (page - 1) * page_size
    
    if current_user.is_platform_admin:
        enterprise_id = None
    else:
        enterprise_id = current_user.enterprise_id
    
    tickets = crud_ticket.get_multi(
        db, skip=skip, limit=page_size,
        enterprise_id=enterprise_id,
        status=status, priority=priority, category=category, search=search
    )
    total = crud_ticket.get_count(
        db, enterprise_id=enterprise_id,
        status=status, priority=priority, category=category
    )
    
    return TicketListResponse(
        items=[build_ticket_response(t, db) for t in tickets],
        total=total,
        page=page,
        page_size=page_size
    )


@router.get(
    "/stats",
    response_model=TicketStatsResponse,
    summary="获取工单统计",
    description="获取工单统计数据"
)
def get_ticket_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    enterprise_id = None if current_user.is_platform_admin else current_user.enterprise_id
    return crud_ticket.get_stats(db, enterprise_id=enterprise_id)


@router.get(
    "/{ticket_id}",
    response_model=TicketDetailResponse,
    summary="获取工单详情",
    description="获取指定工单的详细信息"
)
def get_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    ticket = crud_ticket.get(db, ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="工单不存在")
    
    if not current_user.is_platform_admin and ticket.enterprise_id != current_user.enterprise_id:
        raise HTTPException(status_code=403, detail="无权限查看该工单")
    
    response = build_ticket_response(ticket, db)
    
    messages = crud_ticket_message.get_multi(db, ticket_id)
    message_responses = []
    for msg in messages:
        sender = db.query(User).filter(User.id == msg.sender_id).first()
        message_responses.append(TicketMessageResponse(
            id=msg.id,
            ticket_id=msg.ticket_id,
            sender_id=msg.sender_id,
            sender_type=msg.sender_type,
            sender_name=sender.username if sender else "Unknown",
            content=msg.content,
            attachments=msg.attachments or [],
            is_internal=msg.is_internal,
            created_at=msg.created_at
        ))
    
    return TicketDetailResponse(
        **response.model_dump(),
        messages=message_responses
    )


@router.put(
    "/{ticket_id}",
    response_model=TicketResponse,
    summary="更新工单",
    description="更新工单信息"
)
def update_ticket(
    ticket_id: int,
    ticket: TicketUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    db_ticket = crud_ticket.get(db, ticket_id)
    if not db_ticket:
        raise HTTPException(status_code=404, detail="工单不存在")
    
    if not current_user.is_platform_admin and db_ticket.enterprise_id != current_user.enterprise_id:
        raise HTTPException(status_code=403, detail="无权限修改该工单")
    
    updated = crud_ticket.update(db, ticket_id, ticket)
    return build_ticket_response(updated, db)


@router.post(
    "/{ticket_id}/messages",
    response_model=TicketMessageResponse,
    summary="添加工单回复",
    description="向工单添加回复消息"
)
def add_ticket_message(
    ticket_id: int,
    message: TicketMessageCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    ticket = crud_ticket.get(db, ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="工单不存在")
    
    if not current_user.is_platform_admin and ticket.enterprise_id != current_user.enterprise_id:
        raise HTTPException(status_code=403, detail="无权限回复该工单")
    
    expert = crud_expert.get_by_user_id(db, current_user.id)
    sender_type = "expert" if expert else "user"
    
    db_message = crud_ticket_message.create(
        db, ticket_id=ticket_id, sender_id=current_user.id,
        sender_type=sender_type, message=message
    )
    
    return TicketMessageResponse(
        id=db_message.id,
        ticket_id=db_message.ticket_id,
        sender_id=db_message.sender_id,
        sender_type=db_message.sender_type,
        sender_name=current_user.username,
        content=db_message.content,
        attachments=db_message.attachments or [],
        is_internal=db_message.is_internal,
        created_at=db_message.created_at
    )


@router.post(
    "/{ticket_id}/assign/{expert_id}",
    response_model=TicketResponse,
    summary="指派专家",
    description="将工单指派给专家处理"
)
def assign_expert(
    ticket_id: int,
    expert_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    if not current_user.is_platform_admin and not current_user.is_admin:
        raise HTTPException(status_code=403, detail="无权限指派专家")
    
    ticket = crud_ticket.get(db, ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="工单不存在")
    
    expert = crud_expert.get(db, expert_id)
    if not expert:
        raise HTTPException(status_code=404, detail="专家不存在")
    
    updated = crud_ticket.assign_expert(db, ticket_id, expert_id)
    return build_ticket_response(updated, db)


@router.post(
    "/{ticket_id}/status/{ticket_status}",
    response_model=TicketResponse,
    summary="更新工单状态",
    description="更新工单的处理状态"
)
def update_ticket_status(
    ticket_id: int,
    ticket_status: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    valid_statuses = ["open", "in_progress", "waiting", "resolved", "closed"]
    if ticket_status not in valid_statuses:
        raise HTTPException(status_code=400, detail="无效的状态值")
    
    ticket = crud_ticket.get(db, ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="工单不存在")
    
    if not current_user.is_platform_admin and ticket.enterprise_id != current_user.enterprise_id:
        raise HTTPException(status_code=403, detail="无权限修改该工单")
    
    updated = crud_ticket.update_status(db, ticket_id, ticket_status)
    return build_ticket_response(updated, db)


@router.post(
    "/{ticket_id}/satisfaction",
    response_model=TicketResponse,
    summary="提交满意度评价",
    description="对已解决的工单提交满意度评价"
)
def submit_satisfaction(
    ticket_id: int,
    rating: SatisfactionRating,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    ticket = crud_ticket.get(db, ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="工单不存在")
    
    if ticket.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="只有工单创建者可以提交评价")
    
    if ticket.status not in ["resolved", "closed"]:
        raise HTTPException(status_code=400, detail="只有已解决的工单可以评价")
    
    updated = crud_ticket.add_satisfaction(db, ticket_id, rating.rating, rating.comment)
    
    if ticket.assigned_expert_id:
        crud_expert.add_rating(db, ticket.assigned_expert_id, rating.rating)
    
    return build_ticket_response(updated, db)


@router.delete(
    "/{ticket_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="删除工单",
    description="删除指定工单（软删除）"
)
def delete_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    ticket = crud_ticket.get(db, ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="工单不存在")
    
    if not current_user.is_platform_admin and ticket.enterprise_id != current_user.enterprise_id:
        raise HTTPException(status_code=403, detail="无权限删除该工单")
    
    crud_ticket.delete(db, ticket_id)
    return None
