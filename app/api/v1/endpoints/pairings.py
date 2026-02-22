from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import Optional, List
from pydantic import BaseModel
from app.db.session import get_db
from app.db.models import User, Expert, Enterprise, ExpertEnterprisePairing
from app.api.deps import get_current_active_user

router = APIRouter()


class PairingCreate(BaseModel):
    expert_id: int
    enterprise_id: int
    status: str = "active"
    notes: Optional[str] = None


class PairingUpdate(BaseModel):
    expert_id: Optional[int] = None
    enterprise_id: Optional[int] = None
    status: Optional[str] = None
    notes: Optional[str] = None


class PairingResponse(BaseModel):
    id: int
    expert_id: int
    enterprise_id: int
    status: str
    notes: Optional[str]
    created_at: str
    expert: Optional[dict] = None
    enterprise: Optional[dict] = None

    class Config:
        from_attributes = True


class PairingListResponse(BaseModel):
    items: List[PairingResponse]
    total: int


@router.post(
    "/",
    response_model=PairingResponse,
    status_code=status.HTTP_201_CREATED,
    summary="创建专家-企业配对"
)
def create_pairing(
    pairing: PairingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    if not current_user.is_platform_admin:
        raise HTTPException(status_code=403, detail="需要平台管理员权限")
    
    expert = db.query(Expert).filter(Expert.id == pairing.expert_id).first()
    if not expert:
        raise HTTPException(status_code=404, detail="专家不存在")
    
    enterprise = db.query(Enterprise).filter(Enterprise.id == pairing.enterprise_id).first()
    if not enterprise:
        raise HTTPException(status_code=404, detail="企业不存在")
    
    existing = db.query(ExpertEnterprisePairing).filter(
        ExpertEnterprisePairing.expert_id == pairing.expert_id,
        ExpertEnterprisePairing.enterprise_id == pairing.enterprise_id
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="该专家与企业已存在配对")
    
    db_pairing = ExpertEnterprisePairing(
        expert_id=pairing.expert_id,
        enterprise_id=pairing.enterprise_id,
        status=pairing.status,
        notes=pairing.notes
    )
    db.add(db_pairing)
    db.commit()
    db.refresh(db_pairing)
    
    return _format_pairing(db_pairing, db)


@router.get(
    "/",
    response_model=PairingListResponse,
    summary="获取配对列表"
)
def get_pairings(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    expert_id: Optional[int] = None,
    enterprise_id: Optional[int] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    query = db.query(ExpertEnterprisePairing)
    
    if expert_id:
        query = query.filter(ExpertEnterprisePairing.expert_id == expert_id)
    if enterprise_id:
        query = query.filter(ExpertEnterprisePairing.enterprise_id == enterprise_id)
    if status:
        query = query.filter(ExpertEnterprisePairing.status == status)
    
    total = query.count()
    pairings = query.offset((page - 1) * page_size).limit(page_size).all()
    
    return PairingListResponse(
        items=[_format_pairing(p, db) for p in pairings],
        total=total
    )


@router.get(
    "/{pairing_id}",
    response_model=PairingResponse,
    summary="获取配对详情"
)
def get_pairing(
    pairing_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    pairing = db.query(ExpertEnterprisePairing).filter(
        ExpertEnterprisePairing.id == pairing_id
    ).first()
    
    if not pairing:
        raise HTTPException(status_code=404, detail="配对不存在")
    
    return _format_pairing(pairing, db)


@router.put(
    "/{pairing_id}",
    response_model=PairingResponse,
    summary="更新配对"
)
def update_pairing(
    pairing_id: int,
    pairing_update: PairingUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    if not current_user.is_platform_admin:
        raise HTTPException(status_code=403, detail="需要平台管理员权限")
    
    pairing = db.query(ExpertEnterprisePairing).filter(
        ExpertEnterprisePairing.id == pairing_id
    ).first()
    
    if not pairing:
        raise HTTPException(status_code=404, detail="配对不存在")
    
    update_data = pairing_update.model_dump(exclude_unset=True)
    
    for key, value in update_data.items():
        setattr(pairing, key, value)
    
    db.commit()
    db.refresh(pairing)
    
    return _format_pairing(pairing, db)


@router.delete(
    "/{pairing_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="删除配对"
)
def delete_pairing(
    pairing_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    if not current_user.is_platform_admin:
        raise HTTPException(status_code=403, detail="需要平台管理员权限")
    
    pairing = db.query(ExpertEnterprisePairing).filter(
        ExpertEnterprisePairing.id == pairing_id
    ).first()
    
    if not pairing:
        raise HTTPException(status_code=404, detail="配对不存在")
    
    db.delete(pairing)
    db.commit()
    
    return None


def _format_pairing(pairing: ExpertEnterprisePairing, db: Session) -> PairingResponse:
    expert = db.query(Expert).filter(Expert.id == pairing.expert_id).first()
    enterprise = db.query(Enterprise).filter(Enterprise.id == pairing.enterprise_id).first()
    
    expert_data = None
    if expert:
        user = db.query(User).filter(User.id == expert.user_id).first()
        expert_data = {
            "id": expert.id,
            "user_id": expert.user_id,
            "name": expert.name,
            "specialty": expert.title,
            "user": {
                "username": user.username if user else None
            } if user else None
        }
    
    enterprise_data = None
    if enterprise:
        enterprise_data = {
            "id": enterprise.id,
            "name": enterprise.name,
            "industry": enterprise.industry
        }
    
    return PairingResponse(
        id=pairing.id,
        expert_id=pairing.expert_id,
        enterprise_id=pairing.enterprise_id,
        status=pairing.status,
        notes=pairing.notes,
        created_at=pairing.created_at.isoformat() if pairing.created_at else None,
        expert=expert_data,
        enterprise=enterprise_data
    )
