from typing import Optional, List
from sqlalchemy.orm import Session
from app.db.models import User, Enterprise
from app.schemas.enterprise import EnterpriseCreate, EnterpriseUpdate

# User相关CRUD操作
def get_user(db: Session, user_id: int) -> Optional[User]:
    """根据ID获取用户"""
    return db.query(User).filter(User.id == user_id).first()

def get_user_by_email(db: Session, email: str) -> Optional[User]:
    """根据邮箱获取用户"""
    return db.query(User).filter(User.email == email).first()

def get_user_by_username(db: Session, username: str) -> Optional[User]:
    """根据用户名获取用户"""
    return db.query(User).filter(User.username == username).first()

def get_users(db: Session, skip: int = 0, limit: int = 100) -> List[User]:
    """获取用户列表"""
    return db.query(User).offset(skip).limit(limit).all()

def create_user(db: Session, username: str, email: str, password_hash: str) -> User:
    """创建用户"""
    db_user = User(username=username, email=email, password_hash=password_hash)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

# Enterprise相关CRUD操作
def get_enterprise(db: Session, enterprise_id: int) -> Optional[Enterprise]:
    """根据ID获取企业"""
    return db.query(Enterprise).filter(Enterprise.id == enterprise_id).first()

def get_enterprise_by_name(db: Session, name: str) -> Optional[Enterprise]:
    """根据名称获取企业"""
    return db.query(Enterprise).filter(Enterprise.name == name).first()

def get_enterprises(db: Session, skip: int = 0, limit: int = 100) -> List[Enterprise]:
    """获取企业列表"""
    return db.query(Enterprise).offset(skip).limit(limit).all()

def create_enterprise(db: Session, enterprise: EnterpriseCreate) -> Enterprise:
    """创建企业"""
    db_enterprise = Enterprise(
        name=enterprise.name,
        description=enterprise.description,
        industry=enterprise.industry,
        scale=enterprise.scale,
        status=enterprise.status,
        address=enterprise.address,
        contact_person=enterprise.contact_person,
        contact_phone=enterprise.contact_phone,
        contact_email=enterprise.contact_email,
        website=enterprise.website,
        package_type=enterprise.package_type,
        expiry_date=enterprise.expiry_date
    )
    db.add(db_enterprise)
    db.commit()
    db.refresh(db_enterprise)
    return db_enterprise

def update_enterprise(db: Session, enterprise_id: int, enterprise: EnterpriseUpdate) -> Enterprise:
    """更新企业"""
    db_enterprise = get_enterprise(db, enterprise_id)
    if db_enterprise:
        update_data = enterprise.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_enterprise, field, value)
        db.commit()
        db.refresh(db_enterprise)
    return db_enterprise

def delete_enterprise(db: Session, enterprise_id: int) -> None:
    """删除企业"""
    db_enterprise = get_enterprise(db, enterprise_id)
    if db_enterprise:
        db.delete(db_enterprise)
        db.commit()

# 创建crud_enterprise对象，方便在API中使用
class CRUDEnt_erprise:
    get = get_enterprise
    get_by_name = get_enterprise_by_name
    get_multi = get_enterprises
    create = create_enterprise
    update = update_enterprise
    delete = delete_enterprise

crud_enterprise = CRUDEnt_erprise()