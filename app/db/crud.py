from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func
from datetime import datetime
from app.db.models import User, Enterprise, AuditLog, SystemConfig, ZhipuApiLog
from app.schemas.enterprise import EnterpriseCreate, EnterpriseUpdate
from app.schemas.user import UserCreate, UserUpdate
import json
import bcrypt

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))

class CRUDUser:
    def get(self, db: Session, user_id: int) -> Optional[User]:
        return db.query(User).filter(User.id == user_id).first()
    
    def get_by_email(self, db: Session, email: str) -> Optional[User]:
        return db.query(User).filter(User.email == email).first()
    
    def get_by_username(self, db: Session, username: str) -> Optional[User]:
        return db.query(User).filter(User.username == username).first()
    
    def get_multi(self, db: Session, skip: int = 0, limit: int = 100, 
                  enterprise_id: Optional[int] = None,
                  status: Optional[str] = None,
                  is_admin: Optional[bool] = None,
                  search: Optional[str] = None) -> List[User]:
        query = db.query(User)
        if enterprise_id is not None:
            query = query.filter(User.enterprise_id == enterprise_id)
        if status:
            query = query.filter(User.status == status)
        if is_admin is not None:
            query = query.filter(User.is_admin == is_admin)
        if search:
            query = query.filter(
                or_(
                    User.username.ilike(f"%{search}%"),
                    User.email.ilike(f"%{search}%"),
                    User.position.ilike(f"%{search}%")
                )
            )
        return query.offset(skip).limit(limit).all()
    
    def get_count(self, db: Session, enterprise_id: Optional[int] = None,
                  status: Optional[str] = None,
                  is_admin: Optional[bool] = None) -> int:
        query = db.query(func.count(User.id))
        if enterprise_id is not None:
            query = query.filter(User.enterprise_id == enterprise_id)
        if status:
            query = query.filter(User.status == status)
        if is_admin is not None:
            query = query.filter(User.is_admin == is_admin)
        return query.scalar()
    
    def create(self, db: Session, user: UserCreate) -> User:
        hashed_password = hash_password(user.password)
        db_user = User(
            username=user.username,
            email=user.email,
            password_hash=hashed_password,
            enterprise_id=user.enterprise_id,
            is_admin=user.is_admin,
            is_platform_admin=user.is_platform_admin,
            position=user.position,
            status=user.status if hasattr(user, 'status') else "active"
        )
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
        return db_user
    
    def update(self, db: Session, user_id: int, user: UserUpdate) -> Optional[User]:
        db_user = self.get(db, user_id)
        if not db_user:
            return None
        update_data = user.model_dump(exclude_unset=True)
        if "password" in update_data and update_data["password"]:
            update_data["password_hash"] = hash_password(update_data.pop("password"))
        elif "password" in update_data:
            del update_data["password"]
        for field, value in update_data.items():
            setattr(db_user, field, value)
        db.commit()
        db.refresh(db_user)
        return db_user
    
    def delete(self, db: Session, user_id: int) -> bool:
        db_user = self.get(db, user_id)
        if not db_user:
            return False
        db.delete(db_user)
        db.commit()
        return True
    
    def authenticate(self, db: Session, username: str, password: str) -> Optional[User]:
        user = self.get_by_username(db, username)
        if not user:
            return None
        if not verify_password(password, user.password_hash):
            return None
        return user
    
    def update_last_login(self, db: Session, user_id: int) -> None:
        db_user = self.get(db, user_id)
        if db_user:
            db_user.last_login_at = datetime.utcnow()
            db.commit()

class CRUDEnterprise:
    def get(self, db: Session, enterprise_id: int) -> Optional[Enterprise]:
        return db.query(Enterprise).filter(Enterprise.id == enterprise_id).first()
    
    def get_by_name(self, db: Session, name: str) -> Optional[Enterprise]:
        return db.query(Enterprise).filter(Enterprise.name == name).first()
    
    def get_multi(self, db: Session, skip: int = 0, limit: int = 100,
                  status: Optional[str] = None,
                  industry: Optional[str] = None,
                  search: Optional[str] = None) -> List[Enterprise]:
        query = db.query(Enterprise)
        if status:
            query = query.filter(Enterprise.status == status)
        if industry:
            query = query.filter(Enterprise.industry == industry)
        if search:
            query = query.filter(
                or_(
                    Enterprise.name.ilike(f"%{search}%"),
                    Enterprise.industry.ilike(f"%{search}%"),
                    Enterprise.description.ilike(f"%{search}%")
                )
            )
        return query.offset(skip).limit(limit).all()
    
    def get_count(self, db: Session, status: Optional[str] = None,
                  industry: Optional[str] = None) -> int:
        query = db.query(func.count(Enterprise.id))
        if status:
            query = query.filter(Enterprise.status == status)
        if industry:
            query = query.filter(Enterprise.industry == industry)
        return query.scalar()
    
    def create(self, db: Session, enterprise: EnterpriseCreate) -> Enterprise:
        db_enterprise = Enterprise(**enterprise.model_dump())
        db.add(db_enterprise)
        db.commit()
        db.refresh(db_enterprise)
        return db_enterprise
    
    def update(self, db: Session, enterprise_id: int, enterprise: EnterpriseUpdate) -> Optional[Enterprise]:
        db_enterprise = self.get(db, enterprise_id)
        if not db_enterprise:
            return None
        update_data = enterprise.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_enterprise, field, value)
        db.commit()
        db.refresh(db_enterprise)
        return db_enterprise
    
    def delete(self, db: Session, enterprise_id: int) -> bool:
        db_enterprise = self.get(db, enterprise_id)
        if not db_enterprise:
            return False
        db.delete(db_enterprise)
        db.commit()
        return True
    
    def get_stats(self, db: Session) -> Dict[str, Any]:
        total = db.query(func.count(Enterprise.id)).scalar()
        active = db.query(func.count(Enterprise.id)).filter(
            Enterprise.status == "active"
        ).scalar()
        by_industry = db.query(
            Enterprise.industry,
            func.count(Enterprise.id)
        ).group_by(Enterprise.industry).all()
        by_scale = db.query(
            Enterprise.scale,
            func.count(Enterprise.id)
        ).group_by(Enterprise.scale).all()
        return {
            "total": total,
            "active": active,
            "inactive": total - active,
            "by_industry": dict(by_industry),
            "by_scale": dict(by_scale)
        }

class CRUDAuditLog:
    def create(self, db: Session, user_id: Optional[int], action: str,
               resource_type: str, resource_id: Optional[int] = None,
               details: Optional[Dict] = None, ip_address: Optional[str] = None,
               user_agent: Optional[str] = None) -> AuditLog:
        log = AuditLog(
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            details=json.dumps(details) if details else None,
            ip_address=ip_address,
            user_agent=user_agent
        )
        db.add(log)
        db.commit()
        db.refresh(log)
        return log
    
    def get_multi(self, db: Session, skip: int = 0, limit: int = 100,
                  user_id: Optional[int] = None,
                  action: Optional[str] = None,
                  resource_type: Optional[str] = None) -> List[AuditLog]:
        query = db.query(AuditLog)
        if user_id:
            query = query.filter(AuditLog.user_id == user_id)
        if action:
            query = query.filter(AuditLog.action == action)
        if resource_type:
            query = query.filter(AuditLog.resource_type == resource_type)
        return query.order_by(AuditLog.created_at.desc()).offset(skip).limit(limit).all()

class CRUDSystemConfig:
    def get(self, db: Session, key: str) -> Optional[SystemConfig]:
        return db.query(SystemConfig).filter(SystemConfig.key == key).first()
    
    def get_value(self, db: Session, key: str, default: Any = None) -> Any:
        config = self.get(db, key)
        if config and config.value:
            try:
                return json.loads(config.value)
            except:
                return config.value
        return default
    
    def set_value(self, db: Session, key: str, value: Any, description: Optional[str] = None) -> SystemConfig:
        config = self.get(db, key)
        if config:
            config.value = json.dumps(value) if isinstance(value, (dict, list)) else str(value)
            if description:
                config.description = description
        else:
            config = SystemConfig(
                key=key,
                value=json.dumps(value) if isinstance(value, (dict, list)) else str(value),
                description=description
            )
            db.add(config)
        db.commit()
        db.refresh(config)
        return config
    
    def get_all(self, db: Session) -> List[SystemConfig]:
        return db.query(SystemConfig).all()

crud_user = CRUDUser()
crud_enterprise = CRUDEnterprise()
crud_audit_log = CRUDAuditLog()
crud_system_config = CRUDSystemConfig()


class CRUDZhipuApiLog:
    def create(
        self,
        db: Session,
        user_id: Optional[int],
        enterprise_id: Optional[int],
        api_type: str,
        model: str,
        request_content: Optional[str] = None,
        response_content: Optional[str] = None,
        prompt_tokens: Optional[int] = None,
        completion_tokens: Optional[int] = None,
        total_tokens: Optional[int] = None,
        request_id: Optional[str] = None,
        status: str = "success",
        error_message: Optional[str] = None,
        duration_ms: Optional[int] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> ZhipuApiLog:
        log = ZhipuApiLog(
            user_id=user_id,
            enterprise_id=enterprise_id,
            api_type=api_type,
            model=model,
            request_content=request_content,
            response_content=response_content,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            request_id=request_id,
            status=status,
            error_message=error_message,
            duration_ms=duration_ms,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        db.add(log)
        db.commit()
        db.refresh(log)
        return log

    def get_multi(
        self,
        db: Session,
        skip: int = 0,
        limit: int = 100,
        user_id: Optional[int] = None,
        enterprise_id: Optional[int] = None,
        api_type: Optional[str] = None,
        status: Optional[str] = None,
    ) -> List[ZhipuApiLog]:
        query = db.query(ZhipuApiLog)
        if user_id:
            query = query.filter(ZhipuApiLog.user_id == user_id)
        if enterprise_id:
            query = query.filter(ZhipuApiLog.enterprise_id == enterprise_id)
        if api_type:
            query = query.filter(ZhipuApiLog.api_type == api_type)
        if status:
            query = query.filter(ZhipuApiLog.status == status)
        return query.order_by(ZhipuApiLog.created_at.desc()).offset(skip).limit(limit).all()

    def get_stats(
        self,
        db: Session,
        user_id: Optional[int] = None,
        enterprise_id: Optional[int] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        query = db.query(ZhipuApiLog)
        if user_id:
            query = query.filter(ZhipuApiLog.user_id == user_id)
        if enterprise_id:
            query = query.filter(ZhipuApiLog.enterprise_id == enterprise_id)
        if start_date:
            query = query.filter(ZhipuApiLog.created_at >= start_date)
        if end_date:
            query = query.filter(ZhipuApiLog.created_at <= end_date)

        total_calls = query.count()
        success_calls = query.filter(ZhipuApiLog.status == "success").count()
        failed_calls = query.filter(ZhipuApiLog.status == "error").count()
        total_tokens = query.with_entities(func.sum(ZhipuApiLog.total_tokens)).scalar() or 0
        total_prompt_tokens = query.with_entities(func.sum(ZhipuApiLog.prompt_tokens)).scalar() or 0
        total_completion_tokens = query.with_entities(func.sum(ZhipuApiLog.completion_tokens)).scalar() or 0
        avg_duration = query.with_entities(func.avg(ZhipuApiLog.duration_ms)).scalar() or 0

        by_api_type = (
            db.query(ZhipuApiLog.api_type, func.count(ZhipuApiLog.id))
            .filter(ZhipuApiLog.user_id == user_id if user_id else True)
            .filter(ZhipuApiLog.enterprise_id == enterprise_id if enterprise_id else True)
            .group_by(ZhipuApiLog.api_type)
            .all()
        )

        return {
            "total_calls": total_calls,
            "success_calls": success_calls,
            "failed_calls": failed_calls,
            "total_tokens": total_tokens,
            "total_prompt_tokens": total_prompt_tokens,
            "total_completion_tokens": total_completion_tokens,
            "avg_duration_ms": round(avg_duration, 2) if avg_duration else 0,
            "by_api_type": dict(by_api_type),
        }


crud_zhipu_api_log = CRUDZhipuApiLog()
