from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import Optional
from app.db.session import get_db
from app.db.models import User
from app.db.crud import (
    crud_expert, crud_live_support_session, crud_live_support_message
)
from app.api.deps import get_current_active_user
from app.schemas.support import (
    LiveSupportSessionCreate, LiveSupportSessionResponse,
    LiveSupportSessionDetailResponse, LiveSupportSessionListResponse,
    LiveSupportMessageCreate, LiveSupportMessageResponse,
    WaitingQueueResponse
)

router = APIRouter()


def build_session_response(session, db) -> LiveSupportSessionResponse:
    user = db.query(User).filter(User.id == session.user_id).first()
    expert_name = None
    if session.expert_id:
        expert = crud_expert.get(db, session.expert_id)
        expert_name = expert.name if expert else None
    
    return LiveSupportSessionResponse(
        id=session.id,
        session_no=session.session_no,
        user_id=session.user_id,
        user_name=user.username if user else "Unknown",
        enterprise_id=session.enterprise_id,
        enterprise_name=user.enterprise.name if user and user.enterprise else "Unknown",
        expert_id=session.expert_id,
        expert_name=expert_name,
        status=session.status,
        subject=session.subject,
        category=session.category,
        started_at=session.started_at,
        ended_at=session.ended_at,
        duration_seconds=session.duration_seconds,
        satisfaction_rating=session.satisfaction_rating,
        satisfaction_comment=session.satisfaction_comment,
        created_at=session.created_at,
        updated_at=session.updated_at
    )


@router.post(
    "/",
    response_model=LiveSupportSessionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="创建实时支持会话",
    description="创建新的实时支持会话并加入等待队列"
)
def create_session(
    session: LiveSupportSessionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    db_session = crud_live_support_session.create(
        db, session=session, user_id=current_user.id, enterprise_id=current_user.enterprise_id
    )
    return build_session_response(db_session, db)


@router.get(
    "/queue",
    response_model=WaitingQueueResponse,
    summary="获取等待队列信息",
    description="获取当前用户在等待队列中的位置"
)
def get_queue_position(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    waiting_sessions = crud_live_support_session.get_waiting(db)
    
    position = 0
    for i, s in enumerate(waiting_sessions):
        if s.user_id == current_user.id:
            position = i + 1
            break
    
    available_experts = crud_expert.get_available(db)
    
    return WaitingQueueResponse(
        position=position,
        estimated_wait_minutes=position * 3,
        available_experts=len(available_experts),
        total_waiting=len(waiting_sessions)
    )


@router.get(
    "/",
    response_model=LiveSupportSessionListResponse,
    summary="获取会话列表",
    description="获取实时支持会话列表"
)
def get_sessions(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    skip = (page - 1) * page_size
    
    expert = crud_expert.get_by_user_id(db, current_user.id)
    
    if expert:
        sessions = crud_live_support_session.get_multi(
            db, skip=skip, limit=page_size, expert_id=expert.id, status=status
        )
        total = len(crud_live_support_session.get_multi(
            db, limit=1000, expert_id=expert.id, status=status
        ))
    elif current_user.is_platform_admin:
        sessions = crud_live_support_session.get_multi(
            db, skip=skip, limit=page_size, status=status
        )
        total = len(crud_live_support_session.get_multi(db, limit=1000, status=status))
    else:
        sessions = crud_live_support_session.get_multi(
            db, skip=skip, limit=page_size, user_id=current_user.id, status=status
        )
        total = len(crud_live_support_session.get_multi(
            db, limit=1000, user_id=current_user.id, status=status
        ))
    
    return LiveSupportSessionListResponse(
        items=[build_session_response(s, db) for s in sessions],
        total=total,
        page=page,
        page_size=page_size
    )


@router.get(
    "/waiting",
    response_model=LiveSupportSessionListResponse,
    summary="获取等待中的会话",
    description="获取所有等待专家接入的会话（仅专家可用）"
)
def get_waiting_sessions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    expert = crud_expert.get_by_user_id(db, current_user.id)
    if not expert:
        raise HTTPException(status_code=403, detail="仅专家可查看等待队列")
    
    sessions = crud_live_support_session.get_waiting(db)
    return LiveSupportSessionListResponse(
        items=[build_session_response(s, db) for s in sessions],
        total=len(sessions),
        page=1,
        page_size=len(sessions)
    )


@router.get(
    "/{session_id}",
    response_model=LiveSupportSessionDetailResponse,
    summary="获取会话详情",
    description="获取指定会话的详细信息"
)
def get_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    session = crud_live_support_session.get(db, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")
    
    expert = crud_expert.get_by_user_id(db, current_user.id)
    
    if not current_user.is_platform_admin:
        if session.user_id != current_user.id:
            if not expert or session.expert_id != expert.id:
                raise HTTPException(status_code=403, detail="无权限查看该会话")
    
    response = build_session_response(session, db)
    
    messages = crud_live_support_message.get_multi(db, session_id)
    message_responses = []
    for msg in messages:
        sender = db.query(User).filter(User.id == msg.sender_id).first()
        message_responses.append(LiveSupportMessageResponse(
            id=msg.id,
            session_id=msg.session_id,
            sender_id=msg.sender_id,
            sender_type=msg.sender_type,
            sender_name=sender.username if sender else "Unknown",
            content=msg.content,
            message_type=msg.message_type,
            attachments=msg.attachments or [],
            is_read=msg.is_read,
            created_at=msg.created_at
        ))
    
    return LiveSupportSessionDetailResponse(
        **response.model_dump(),
        messages=message_responses
    )


@router.post(
    "/{session_id}/accept",
    response_model=LiveSupportSessionResponse,
    summary="接受会话",
    description="专家接受等待中的会话"
)
def accept_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    expert = crud_expert.get_by_user_id(db, current_user.id)
    if not expert:
        raise HTTPException(status_code=403, detail="仅专家可接受会话")
    
    session = crud_live_support_session.get(db, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")
    
    if session.status != "waiting":
        raise HTTPException(status_code=400, detail="会话不在等待状态")
    
    updated = crud_live_support_session.assign_expert(db, session_id, expert.id)
    if not updated:
        raise HTTPException(status_code=400, detail="无法接受该会话")
    
    crud_expert.increment_sessions(db, expert.id)
    
    return build_session_response(updated, db)


@router.post(
    "/{session_id}/end",
    response_model=LiveSupportSessionResponse,
    summary="结束会话",
    description="结束当前会话"
)
def end_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    session = crud_live_support_session.get(db, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")
    
    expert = crud_expert.get_by_user_id(db, current_user.id)
    
    if not current_user.is_platform_admin:
        if session.user_id != current_user.id:
            if not expert or session.expert_id != expert.id:
                raise HTTPException(status_code=403, detail="无权限结束该会话")
    
    updated = crud_live_support_session.end_session(db, session_id)
    
    if expert and session.expert_id == expert.id:
        crud_expert.decrement_sessions(db, expert.id)
    
    return build_session_response(updated, db)


@router.post(
    "/{session_id}/messages",
    response_model=LiveSupportMessageResponse,
    summary="发送消息",
    description="在会话中发送消息"
)
def send_message(
    session_id: int,
    message: LiveSupportMessageCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    session = crud_live_support_session.get(db, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")
    
    if session.status != "active":
        raise HTTPException(status_code=400, detail="会话未激活或已结束")
    
    expert = crud_expert.get_by_user_id(db, current_user.id)
    
    if not current_user.is_platform_admin:
        if session.user_id != current_user.id:
            if not expert or session.expert_id != expert.id:
                raise HTTPException(status_code=403, detail="无权限发送消息")
    
    sender_type = "expert" if expert else "user"
    
    db_message = crud_live_support_message.create(
        db, session_id=session_id, sender_id=current_user.id,
        sender_type=sender_type, message=message
    )
    
    return LiveSupportMessageResponse(
        id=db_message.id,
        session_id=db_message.session_id,
        sender_id=db_message.sender_id,
        sender_type=db_message.sender_type,
        sender_name=current_user.username,
        content=db_message.content,
        message_type=db_message.message_type,
        attachments=db_message.attachments or [],
        is_read=db_message.is_read,
        created_at=db_message.created_at
    )


@router.get(
    "/{session_id}/messages",
    response_model=list[LiveSupportMessageResponse],
    summary="获取会话消息",
    description="获取会话中的所有消息"
)
def get_messages(
    session_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    session = crud_live_support_session.get(db, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")
    
    expert = crud_expert.get_by_user_id(db, current_user.id)
    
    if not current_user.is_platform_admin:
        if session.user_id != current_user.id:
            if not expert or session.expert_id != expert.id:
                raise HTTPException(status_code=403, detail="无权限查看消息")
    
    messages = crud_live_support_message.get_multi(db, session_id, skip, limit)
    
    sender_type = "expert" if expert else "user"
    crud_live_support_message.mark_as_read(db, session_id, sender_type)
    
    message_responses = []
    for msg in messages:
        sender = db.query(User).filter(User.id == msg.sender_id).first()
        message_responses.append(LiveSupportMessageResponse(
            id=msg.id,
            session_id=msg.session_id,
            sender_id=msg.sender_id,
            sender_type=msg.sender_type,
            sender_name=sender.username if sender else "Unknown",
            content=msg.content,
            message_type=msg.message_type,
            attachments=msg.attachments or [],
            is_read=msg.is_read,
            created_at=msg.created_at
        ))
    
    return message_responses


@router.post(
    "/{session_id}/satisfaction",
    response_model=LiveSupportSessionResponse,
    summary="提交满意度评价",
    description="对已结束的会话提交满意度评价"
)
def submit_satisfaction(
    session_id: int,
    rating: int = Query(..., ge=1, le=5),
    comment: Optional[str] = Query(None, max_length=500),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    session = crud_live_support_session.get(db, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")
    
    if session.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="只有会话创建者可以提交评价")
    
    if session.status != "ended":
        raise HTTPException(status_code=400, detail="只有已结束的会话可以评价")
    
    updated = crud_live_support_session.add_satisfaction(db, session_id, rating, comment)
    
    if session.expert_id:
        crud_expert.add_rating(db, session.expert_id, rating)
    
    return build_session_response(updated, db)
