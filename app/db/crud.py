from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func
from datetime import datetime
from app.db.models import User, Enterprise, AuditLog, SystemConfig, ZhipuApiLog, EnterpriseDashboard
from app.schemas.enterprise import EnterpriseCreate, EnterpriseUpdate
from app.schemas.user import UserCreate, UserUpdate
import json
import bcrypt

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))

class CRUDUser:
    def get(self, db: Session, user_id: int, include_deleted: bool = False) -> Optional[User]:
        query = db.query(User).filter(User.id == user_id)
        if not include_deleted:
            query = query.filter(User.is_deleted == False)
        return query.first()
    
    def get_by_email(self, db: Session, email: str, include_deleted: bool = False) -> Optional[User]:
        query = db.query(User).filter(User.email == email)
        if not include_deleted:
            query = query.filter(User.is_deleted == False)
        return query.first()
    
    def get_by_username(self, db: Session, username: str, include_deleted: bool = False) -> Optional[User]:
        query = db.query(User).filter(User.username == username)
        if not include_deleted:
            query = query.filter(User.is_deleted == False)
        return query.first()
    
    def get_multi(self, db: Session, skip: int = 0, limit: int = 100, 
                  enterprise_id: Optional[int] = None,
                  status: Optional[str] = None,
                  is_admin: Optional[bool] = None,
                  search: Optional[str] = None,
                  include_deleted: bool = False) -> List[User]:
        query = db.query(User)
        if not include_deleted:
            query = query.filter(User.is_deleted == False)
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
                  is_admin: Optional[bool] = None,
                  include_deleted: bool = False) -> int:
        query = db.query(func.count(User.id))
        if not include_deleted:
            query = query.filter(User.is_deleted == False)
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
    
    def delete(self, db: Session, user_id: int, hard_delete: bool = False) -> bool:
        db_user = self.get(db, user_id, include_deleted=True)
        if not db_user:
            return False
        if hard_delete:
            db.delete(db_user)
        else:
            db_user.is_deleted = True
            db_user.deleted_at = datetime.utcnow()
        db.commit()
        return True
    
    def restore(self, db: Session, user_id: int) -> bool:
        db_user = self.get(db, user_id, include_deleted=True)
        if not db_user or not db_user.is_deleted:
            return False
        db_user.is_deleted = False
        db_user.deleted_at = None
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
    def get(self, db: Session, enterprise_id: int, include_deleted: bool = False) -> Optional[Enterprise]:
        query = db.query(Enterprise).filter(Enterprise.id == enterprise_id)
        if not include_deleted:
            query = query.filter(Enterprise.is_deleted == False)
        return query.first()
    
    def get_by_name(self, db: Session, name: str, include_deleted: bool = False) -> Optional[Enterprise]:
        query = db.query(Enterprise).filter(Enterprise.name == name)
        if not include_deleted:
            query = query.filter(Enterprise.is_deleted == False)
        return query.first()
    
    def get_multi(self, db: Session, skip: int = 0, limit: int = 100,
                  status: Optional[str] = None,
                  industry: Optional[str] = None,
                  search: Optional[str] = None,
                  include_deleted: bool = False) -> List[Enterprise]:
        query = db.query(Enterprise)
        if not include_deleted:
            query = query.filter(Enterprise.is_deleted == False)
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
                  industry: Optional[str] = None,
                  include_deleted: bool = False) -> int:
        query = db.query(func.count(Enterprise.id))
        if not include_deleted:
            query = query.filter(Enterprise.is_deleted == False)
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
    
    def delete(self, db: Session, enterprise_id: int, hard_delete: bool = False) -> bool:
        db_enterprise = self.get(db, enterprise_id, include_deleted=True)
        if not db_enterprise:
            return False
        if hard_delete:
            db.delete(db_enterprise)
        else:
            db_enterprise.is_deleted = True
            db_enterprise.deleted_at = datetime.utcnow()
        db.commit()
        return True
    
    def restore(self, db: Session, enterprise_id: int) -> bool:
        db_enterprise = self.get(db, enterprise_id, include_deleted=True)
        if not db_enterprise or not db_enterprise.is_deleted:
            return False
        db_enterprise.is_deleted = False
        db_enterprise.deleted_at = None
        db.commit()
        return True
    
    def get_stats(self, db: Session, include_deleted: bool = False) -> Dict[str, Any]:
        query = db.query(Enterprise)
        if not include_deleted:
            query = query.filter(Enterprise.is_deleted == False)
        total = query.count()
        active = db.query(func.count(Enterprise.id)).filter(
            Enterprise.status == "active",
            Enterprise.is_deleted == False if not include_deleted else True
        ).scalar()
        by_industry = db.query(
            Enterprise.industry,
            func.count(Enterprise.id)
        ).filter(
            Enterprise.is_deleted == False if not include_deleted else True
        ).group_by(Enterprise.industry).all()
        by_scale = db.query(
            Enterprise.scale,
            func.count(Enterprise.id)
        ).filter(
            Enterprise.is_deleted == False if not include_deleted else True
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


class CRUDEnterpriseDashboard:
    def get(self, db: Session, enterprise_id: int) -> Optional[EnterpriseDashboard]:
        return db.query(EnterpriseDashboard).filter(
            EnterpriseDashboard.enterprise_id == enterprise_id
        ).first()
    
    def get_or_create(self, db: Session, enterprise_id: int) -> EnterpriseDashboard:
        dashboard = self.get(db, enterprise_id)
        if dashboard:
            return dashboard
        
        default_traffic_trend = [
            {"day": "Mon", "value": 1200000},
            {"day": "Tue", "value": 1320000},
            {"day": "Wed", "value": 1010000},
            {"day": "Thu", "value": 1340000},
            {"day": "Fri", "value": 900000},
            {"day": "Sat", "value": 2300000},
            {"day": "Sun", "value": 2100000}
        ]
        
        default_category_sales = [
            {"name": "Skincare", "value": 1048},
            {"name": "Makeup", "value": 735},
            {"name": "Body", "value": 580},
            {"name": "Hair", "value": 484},
            {"name": "Fragrance", "value": 300}
        ]
        
        dashboard = EnterpriseDashboard(
            enterprise_id=enterprise_id,
            total_impressions=24500000.0,
            impressions_change=12.5,
            avg_ctr=3.2,
            ctr_change=-0.4,
            est_gmv=842000.0,
            gmv_change=8.2,
            risk_intercepted=15,
            traffic_trend=default_traffic_trend,
            category_sales=default_category_sales
        )
        db.add(dashboard)
        db.commit()
        db.refresh(dashboard)
        return dashboard
    
    def update(self, db: Session, enterprise_id: int, data: Dict[str, Any]) -> Optional[EnterpriseDashboard]:
        dashboard = self.get(db, enterprise_id)
        if not dashboard:
            return None
        
        for field, value in data.items():
            if hasattr(dashboard, field):
                setattr(dashboard, field, value)
        
        db.commit()
        db.refresh(dashboard)
        return dashboard
    
    def update_metrics(
        self, 
        db: Session, 
        enterprise_id: int,
        total_impressions: Optional[float] = None,
        impressions_change: Optional[float] = None,
        avg_ctr: Optional[float] = None,
        ctr_change: Optional[float] = None,
        est_gmv: Optional[float] = None,
        gmv_change: Optional[float] = None,
        risk_intercepted: Optional[int] = None,
        traffic_trend: Optional[List] = None,
        category_sales: Optional[List] = None
    ) -> Optional[EnterpriseDashboard]:
        dashboard = self.get_or_create(db, enterprise_id)
        
        if total_impressions is not None:
            dashboard.total_impressions = total_impressions
        if impressions_change is not None:
            dashboard.impressions_change = impressions_change
        if avg_ctr is not None:
            dashboard.avg_ctr = avg_ctr
        if ctr_change is not None:
            dashboard.ctr_change = ctr_change
        if est_gmv is not None:
            dashboard.est_gmv = est_gmv
        if gmv_change is not None:
            dashboard.gmv_change = gmv_change
        if risk_intercepted is not None:
            dashboard.risk_intercepted = risk_intercepted
        if traffic_trend is not None:
            dashboard.traffic_trend = traffic_trend
        if category_sales is not None:
            dashboard.category_sales = category_sales
        
        db.commit()
        db.refresh(dashboard)
        return dashboard


crud_enterprise_dashboard = CRUDEnterpriseDashboard()


from app.db.models import Ticket, TicketMessage, Expert, LiveSupportSession, LiveSupportMessage
from app.schemas.ticket import TicketCreate, TicketUpdate, TicketMessageCreate
from app.schemas.support import ExpertCreate, ExpertUpdate, LiveSupportSessionCreate, LiveSupportMessageCreate
import uuid


def generate_ticket_no() -> str:
    date_str = datetime.now().strftime("%Y%m%d")
    random_str = uuid.uuid4().hex[:6].upper()
    return f"TK{date_str}{random_str}"


def generate_session_no() -> str:
    date_str = datetime.now().strftime("%Y%m%d%H%M")
    random_str = uuid.uuid4().hex[:4].upper()
    return f"LS{date_str}{random_str}"


class CRUDTicket:
    def get(self, db: Session, ticket_id: int, include_deleted: bool = False) -> Optional[Ticket]:
        query = db.query(Ticket).filter(Ticket.id == ticket_id)
        if not include_deleted:
            query = query.filter(Ticket.is_deleted == False)
        return query.first()
    
    def get_by_ticket_no(self, db: Session, ticket_no: str, include_deleted: bool = False) -> Optional[Ticket]:
        query = db.query(Ticket).filter(Ticket.ticket_no == ticket_no)
        if not include_deleted:
            query = query.filter(Ticket.is_deleted == False)
        return query.first()
    
    def get_multi(
        self,
        db: Session,
        skip: int = 0,
        limit: int = 100,
        user_id: Optional[int] = None,
        enterprise_id: Optional[int] = None,
        assigned_expert_id: Optional[int] = None,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        category: Optional[str] = None,
        search: Optional[str] = None,
        include_deleted: bool = False
    ) -> List[Ticket]:
        query = db.query(Ticket)
        if not include_deleted:
            query = query.filter(Ticket.is_deleted == False)
        if user_id:
            query = query.filter(Ticket.user_id == user_id)
        if enterprise_id:
            query = query.filter(Ticket.enterprise_id == enterprise_id)
        if assigned_expert_id:
            query = query.filter(Ticket.assigned_expert_id == assigned_expert_id)
        if status:
            query = query.filter(Ticket.status == status)
        if priority:
            query = query.filter(Ticket.priority == priority)
        if category:
            query = query.filter(Ticket.category == category)
        if search:
            query = query.filter(
                or_(
                    Ticket.title.ilike(f"%{search}%"),
                    Ticket.description.ilike(f"%{search}%"),
                    Ticket.ticket_no.ilike(f"%{search}%")
                )
            )
        return query.order_by(Ticket.created_at.desc()).offset(skip).limit(limit).all()
    
    def get_count(
        self,
        db: Session,
        user_id: Optional[int] = None,
        enterprise_id: Optional[int] = None,
        assigned_expert_id: Optional[int] = None,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        category: Optional[str] = None,
        include_deleted: bool = False
    ) -> int:
        query = db.query(func.count(Ticket.id))
        if not include_deleted:
            query = query.filter(Ticket.is_deleted == False)
        if user_id:
            query = query.filter(Ticket.user_id == user_id)
        if enterprise_id:
            query = query.filter(Ticket.enterprise_id == enterprise_id)
        if assigned_expert_id:
            query = query.filter(Ticket.assigned_expert_id == assigned_expert_id)
        if status:
            query = query.filter(Ticket.status == status)
        if priority:
            query = query.filter(Ticket.priority == priority)
        if category:
            query = query.filter(Ticket.category == category)
        return query.scalar()
    
    def create(self, db: Session, ticket: TicketCreate, user_id: int, enterprise_id: int) -> Ticket:
        db_ticket = Ticket(
            ticket_no=generate_ticket_no(),
            title=ticket.title,
            description=ticket.description,
            category=ticket.category.value if hasattr(ticket.category, 'value') else ticket.category,
            priority=ticket.priority.value if hasattr(ticket.priority, 'value') else ticket.priority,
            user_id=user_id,
            enterprise_id=enterprise_id,
            attachments=ticket.attachments or [],
            tags=ticket.tags or []
        )
        db.add(db_ticket)
        db.commit()
        db.refresh(db_ticket)
        return db_ticket
    
    def update(self, db: Session, ticket_id: int, ticket: TicketUpdate) -> Optional[Ticket]:
        db_ticket = self.get(db, ticket_id)
        if not db_ticket:
            return None
        update_data = ticket.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            if hasattr(db_ticket, field):
                if hasattr(value, 'value'):
                    value = value.value
                setattr(db_ticket, field, value)
        db.commit()
        db.refresh(db_ticket)
        return db_ticket
    
    def delete(self, db: Session, ticket_id: int, hard_delete: bool = False) -> bool:
        db_ticket = self.get(db, ticket_id, include_deleted=True)
        if not db_ticket:
            return False
        if hard_delete:
            db.delete(db_ticket)
        else:
            db_ticket.is_deleted = True
            db_ticket.deleted_at = datetime.utcnow()
        db.commit()
        return True
    
    def assign_expert(self, db: Session, ticket_id: int, expert_id: int) -> Optional[Ticket]:
        db_ticket = self.get(db, ticket_id)
        if not db_ticket:
            return None
        db_ticket.assigned_expert_id = expert_id
        if db_ticket.status == "open":
            db_ticket.status = "in_progress"
        db.commit()
        db.refresh(db_ticket)
        return db_ticket
    
    def update_status(self, db: Session, ticket_id: int, status: str) -> Optional[Ticket]:
        db_ticket = self.get(db, ticket_id)
        if not db_ticket:
            return None
        db_ticket.status = status
        if status == "resolved":
            db_ticket.resolved_at = datetime.utcnow()
        elif status == "closed":
            db_ticket.closed_at = datetime.utcnow()
        db.commit()
        db.refresh(db_ticket)
        return db_ticket
    
    def add_satisfaction(self, db: Session, ticket_id: int, rating: int, comment: Optional[str] = None) -> Optional[Ticket]:
        db_ticket = self.get(db, ticket_id)
        if not db_ticket:
            return None
        db_ticket.satisfaction_rating = rating
        db_ticket.satisfaction_comment = comment
        db.commit()
        db.refresh(db_ticket)
        return db_ticket
    
    def get_stats(self, db: Session, enterprise_id: Optional[int] = None) -> Dict[str, Any]:
        query = db.query(Ticket).filter(Ticket.is_deleted == False)
        if enterprise_id:
            query = query.filter(Ticket.enterprise_id == enterprise_id)
        
        total = query.count()
        open_count = query.filter(Ticket.status == "open").count()
        in_progress = query.filter(Ticket.status == "in_progress").count()
        waiting = query.filter(Ticket.status == "waiting").count()
        resolved = query.filter(Ticket.status == "resolved").count()
        closed = query.filter(Ticket.status == "closed").count()
        
        by_priority = db.query(
            Ticket.priority, func.count(Ticket.id)
        ).filter(
            Ticket.is_deleted == False,
            Ticket.enterprise_id == enterprise_id if enterprise_id else True
        ).group_by(Ticket.priority).all()
        
        by_category = db.query(
            Ticket.category, func.count(Ticket.id)
        ).filter(
            Ticket.is_deleted == False,
            Ticket.enterprise_id == enterprise_id if enterprise_id else True
        ).group_by(Ticket.category).all()
        
        resolved_tickets = db.query(Ticket).filter(
            Ticket.is_deleted == False,
            Ticket.status.in_(["resolved", "closed"]),
            Ticket.first_response_at.isnot(None),
            Ticket.resolved_at.isnot(None)
        )
        if enterprise_id:
            resolved_tickets = resolved_tickets.filter(Ticket.enterprise_id == enterprise_id)
        
        total_response_hours = 0
        response_count = 0
        for ticket in resolved_tickets.all():
            if ticket.first_response_at and ticket.created_at:
                delta = ticket.first_response_at - ticket.created_at
                total_response_hours += delta.total_seconds() / 3600
                response_count += 1
        
        avg_response_time_hours = round(total_response_hours / response_count, 2) if response_count > 0 else 0
        
        total_resolution_hours = 0
        resolution_count = 0
        for ticket in resolved_tickets.all():
            if ticket.resolved_at and ticket.created_at:
                delta = ticket.resolved_at - ticket.created_at
                total_resolution_hours += delta.total_seconds() / 3600
                resolution_count += 1
        
        avg_resolution_time_hours = round(total_resolution_hours / resolution_count, 2) if resolution_count > 0 else 0
        
        return {
            "total": total,
            "open": open_count,
            "in_progress": in_progress,
            "waiting": waiting,
            "resolved": resolved,
            "closed": closed,
            "by_priority": dict(by_priority),
            "by_category": dict(by_category),
            "avg_response_time_hours": avg_response_time_hours,
            "avg_resolution_time_hours": avg_resolution_time_hours
        }


class CRUDTicketMessage:
    def create(
        self,
        db: Session,
        ticket_id: int,
        sender_id: int,
        sender_type: str,
        message: TicketMessageCreate
    ) -> TicketMessage:
        db_message = TicketMessage(
            ticket_id=ticket_id,
            sender_id=sender_id,
            sender_type=sender_type,
            content=message.content,
            attachments=message.attachments or [],
            is_internal=message.is_internal
        )
        db.add(db_message)
        
        ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
        if ticket and ticket.first_response_at is None and sender_type == "expert":
            ticket.first_response_at = datetime.utcnow()
        
        db.commit()
        db.refresh(db_message)
        return db_message
    
    def get_multi(self, db: Session, ticket_id: int, skip: int = 0, limit: int = 100) -> List[TicketMessage]:
        return db.query(TicketMessage).filter(
            TicketMessage.ticket_id == ticket_id
        ).order_by(TicketMessage.created_at.asc()).offset(skip).limit(limit).all()


class CRUDExpert:
    def get(self, db: Session, expert_id: int) -> Optional[Expert]:
        return db.query(Expert).filter(Expert.id == expert_id).first()
    
    def get_by_user_id(self, db: Session, user_id: int) -> Optional[Expert]:
        return db.query(Expert).filter(Expert.user_id == user_id).first()
    
    def get_multi(
        self,
        db: Session,
        skip: int = 0,
        limit: int = 100,
        status: Optional[str] = None,
        specialty: Optional[str] = None,
        is_active: Optional[bool] = None
    ) -> List[Expert]:
        from app.db.models import ExpertEnterprisePairing
        query = db.query(Expert)
        if status:
            query = query.filter(Expert.status == status)
        if specialty:
            query = query.filter(Expert.specialties.contains([specialty]))
        if is_active is not None:
            query = query.filter(Expert.is_active == is_active)
        experts = query.offset(skip).limit(limit).all()
        
        for expert in experts:
            enterprise_count = db.query(func.count(ExpertEnterprisePairing.id)).filter(
                ExpertEnterprisePairing.expert_id == expert.id,
                ExpertEnterprisePairing.status == "active"
            ).scalar() or 0
            expert.assigned_enterprises_count = enterprise_count
        
        return experts
    
    def get_available(self, db: Session, specialty: Optional[str] = None) -> List[Expert]:
        from app.db.models import ExpertEnterprisePairing
        query = db.query(Expert).filter(
            Expert.is_active == True,
            Expert.status.in_(["online", "busy"]),
            Expert.current_sessions < Expert.max_concurrent_sessions
        )
        if specialty:
            query = query.filter(Expert.specialties.contains([specialty]))
        experts = query.all()
        
        for expert in experts:
            enterprise_count = db.query(func.count(ExpertEnterprisePairing.id)).filter(
                ExpertEnterprisePairing.expert_id == expert.id,
                ExpertEnterprisePairing.status == "active"
            ).scalar() or 0
            expert.assigned_enterprises_count = enterprise_count
        
        return experts
    
    def create(self, db: Session, expert: ExpertCreate) -> Expert:
        db_expert = Expert(
            user_id=expert.user_id,
            name=expert.name,
            title=expert.title,
            specialties=expert.specialties,
            bio=expert.bio,
            avatar=expert.avatar,
            max_concurrent_sessions=expert.max_concurrent_sessions
        )
        db.add(db_expert)
        db.commit()
        db.refresh(db_expert)
        return db_expert
    
    def update(self, db: Session, expert_id: int, expert: ExpertUpdate) -> Optional[Expert]:
        db_expert = self.get(db, expert_id)
        if not db_expert:
            return None
        update_data = expert.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            if hasattr(db_expert, field):
                if hasattr(value, 'value'):
                    value = value.value
                setattr(db_expert, field, value)
        db.commit()
        db.refresh(db_expert)
        return db_expert
    
    def update_status(self, db: Session, expert_id: int, status: str) -> Optional[Expert]:
        db_expert = self.get(db, expert_id)
        if not db_expert:
            return None
        db_expert.status = status
        db.commit()
        db.refresh(db_expert)
        return db_expert
    
    def increment_sessions(self, db: Session, expert_id: int) -> Optional[Expert]:
        db_expert = self.get(db, expert_id)
        if not db_expert:
            return None
        db_expert.current_sessions += 1
        if db_expert.current_sessions >= db_expert.max_concurrent_sessions:
            db_expert.status = "busy"
        db.commit()
        db.refresh(db_expert)
        return db_expert
    
    def decrement_sessions(self, db: Session, expert_id: int) -> Optional[Expert]:
        db_expert = self.get(db, expert_id)
        if not db_expert:
            return None
        db_expert.current_sessions = max(0, db_expert.current_sessions - 1)
        if db_expert.current_sessions < db_expert.max_concurrent_sessions and db_expert.status == "busy":
            db_expert.status = "online"
        db.commit()
        db.refresh(db_expert)
        return db_expert
    
    def add_rating(self, db: Session, expert_id: int, rating: int) -> Optional[Expert]:
        db_expert = self.get(db, expert_id)
        if not db_expert:
            return None
        total = db_expert.total_ratings
        avg = db_expert.avg_rating or 0
        new_avg = ((avg * total) + rating) / (total + 1)
        db_expert.avg_rating = round(new_avg, 2)
        db_expert.total_ratings = total + 1
        db.commit()
        db.refresh(db_expert)
        return db_expert
    
    def increment_resolved(self, db: Session, expert_id: int) -> Optional[Expert]:
        db_expert = self.get(db, expert_id)
        if not db_expert:
            return None
        db_expert.total_tickets_resolved += 1
        db.commit()
        db.refresh(db_expert)
        return db_expert
    
    def remove(self, db: Session, expert_id: int) -> bool:
        db_expert = self.get(db, expert_id)
        if not db_expert:
            return False
        db.delete(db_expert)
        db.commit()
        return True


class CRUDLiveSupportSession:
    def get(self, db: Session, session_id: int) -> Optional[LiveSupportSession]:
        return db.query(LiveSupportSession).filter(LiveSupportSession.id == session_id).first()
    
    def get_by_session_no(self, db: Session, session_no: str) -> Optional[LiveSupportSession]:
        return db.query(LiveSupportSession).filter(LiveSupportSession.session_no == session_no).first()
    
    def get_multi(
        self,
        db: Session,
        skip: int = 0,
        limit: int = 100,
        user_id: Optional[int] = None,
        enterprise_id: Optional[int] = None,
        expert_id: Optional[int] = None,
        status: Optional[str] = None
    ) -> List[LiveSupportSession]:
        query = db.query(LiveSupportSession)
        if user_id:
            query = query.filter(LiveSupportSession.user_id == user_id)
        if enterprise_id:
            query = query.filter(LiveSupportSession.enterprise_id == enterprise_id)
        if expert_id:
            query = query.filter(LiveSupportSession.expert_id == expert_id)
        if status:
            query = query.filter(LiveSupportSession.status == status)
        return query.order_by(LiveSupportSession.created_at.desc()).offset(skip).limit(limit).all()
    
    def get_waiting(self, db: Session) -> List[LiveSupportSession]:
        return db.query(LiveSupportSession).filter(
            LiveSupportSession.status == "waiting"
        ).order_by(LiveSupportSession.created_at.asc()).all()
    
    def create(self, db: Session, session: LiveSupportSessionCreate, user_id: int, enterprise_id: int) -> LiveSupportSession:
        db_session = LiveSupportSession(
            session_no=generate_session_no(),
            user_id=user_id,
            enterprise_id=enterprise_id,
            subject=session.subject,
            category=session.category
        )
        db.add(db_session)
        db.commit()
        db.refresh(db_session)
        return db_session
    
    def assign_expert(self, db: Session, session_id: int, expert_id: int) -> Optional[LiveSupportSession]:
        db_session = self.get(db, session_id)
        if not db_session or db_session.status != "waiting":
            return None
        db_session.expert_id = expert_id
        db_session.status = "active"
        db_session.started_at = datetime.utcnow()
        db.commit()
        db.refresh(db_session)
        return db_session
    
    def end_session(self, db: Session, session_id: int) -> Optional[LiveSupportSession]:
        db_session = self.get(db, session_id)
        if not db_session:
            return None
        db_session.status = "ended"
        db_session.ended_at = datetime.utcnow()
        if db_session.started_at:
            db_session.duration_seconds = int((db_session.ended_at - db_session.started_at).total_seconds())
        db.commit()
        db.refresh(db_session)
        return db_session
    
    def add_satisfaction(self, db: Session, session_id: int, rating: int, comment: Optional[str] = None) -> Optional[LiveSupportSession]:
        db_session = self.get(db, session_id)
        if not db_session:
            return None
        db_session.satisfaction_rating = rating
        db_session.satisfaction_comment = comment
        db.commit()
        db.refresh(db_session)
        return db_session


class CRUDLiveSupportMessage:
    def create(
        self,
        db: Session,
        session_id: int,
        sender_id: int,
        sender_type: str,
        message: LiveSupportMessageCreate
    ) -> LiveSupportMessage:
        db_message = LiveSupportMessage(
            session_id=session_id,
            sender_id=sender_id,
            sender_type=sender_type,
            content=message.content,
            message_type=message.message_type,
            attachments=message.attachments or []
        )
        db.add(db_message)
        db.commit()
        db.refresh(db_message)
        return db_message
    
    def get_multi(self, db: Session, session_id: int, skip: int = 0, limit: int = 100) -> List[LiveSupportMessage]:
        return db.query(LiveSupportMessage).filter(
            LiveSupportMessage.session_id == session_id
        ).order_by(LiveSupportMessage.created_at.asc()).offset(skip).limit(limit).all()
    
    def mark_as_read(self, db: Session, session_id: int, sender_type: str) -> int:
        result = db.query(LiveSupportMessage).filter(
            LiveSupportMessage.session_id == session_id,
            LiveSupportMessage.sender_type != sender_type,
            LiveSupportMessage.is_read == False
        ).update({"is_read": True})
        db.commit()
        return result


crud_ticket = CRUDTicket()
crud_ticket_message = CRUDTicketMessage()
crud_expert = CRUDExpert()
crud_live_support_session = CRUDLiveSupportSession()
crud_live_support_message = CRUDLiveSupportMessage()
