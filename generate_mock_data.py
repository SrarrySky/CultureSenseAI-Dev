import argparse
import logging
import random
import string
import uuid
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional
import bcrypt

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.session import Base, get_database_url
from app.db.models import (
    AuditLog,
    Enterprise,
    EnterpriseDashboard,
    Expert,
    ExpertEnterprisePairing,
    LiveSupportMessage,
    LiveSupportSession,
    Ticket,
    TicketMessage,
    User,
    ZhipuApiLog,
)


ENTERPRISE_STATUSES = ["active", "inactive", "suspended"]
ENTERPRISE_SCALES = ["1-50", "51-200", "201-500", "501-1000", "1000+"]
PACKAGE_TYPES = ["基础版", "企业版", "旗舰版"]
USER_STATUSES = ["active", "inactive", "suspended"]
EXPERT_STATUSES = ["online", "busy", "offline", "away"]
EXPERT_SPECIALTIES = ["technical", "business", "compliance", "hr", "finance", "general"]
PAIRING_STATUSES = ["active", "inactive"]
TICKET_STATUSES = ["open", "in_progress", "waiting", "resolved", "closed"]
TICKET_PRIORITIES = ["low", "medium", "high", "urgent"]
TICKET_CATEGORIES = ["technical", "business", "feature", "complaint", "consultation", "other"]
SESSION_STATUSES = ["waiting", "active", "ended", "timeout"]
MESSAGE_TYPES = ["text", "text", "text", "text", "image"]
API_TYPES = ["risk_analysis", "trend_script", "trend_fetch", "video_analysis"]
API_MODELS = ["glm-4.5", "glm-4-air", "glm-4v"]


MOCK_PASSWORD_HASHES: Dict[str, str] = {}


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def get_mock_password_hash(password: str) -> str:
    if password not in MOCK_PASSWORD_HASHES:
        MOCK_PASSWORD_HASHES[password] = hash_password(password)
    return MOCK_PASSWORD_HASHES[password]


def create_script_session():
    db_url = get_database_url()
    engine_args = {"echo": False, "pool_pre_ping": True}
    if db_url.startswith("sqlite"):
        engine_args["connect_args"] = {"check_same_thread": False}
        engine_args["poolclass"] = StaticPool
    script_engine = create_engine(db_url, **engine_args)
    return sessionmaker(autocommit=False, autoflush=False, bind=script_engine)()


def setup_quiet_logging() -> None:
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)


def log_progress(step: str, current: int, total: int) -> None:
    if total <= 0:
        return
    if current == total or current % max(total // 10, 1) == 0:
        print(f"[进度] {step}: {current}/{total} ({current * 100 // total}%)", flush=True)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def generate_ticket_no() -> str:
    # tickets.ticket_no 最长 20 字符，使用 UUID 避免批量生成时碰撞
    return f"TK{uuid.uuid4().hex[:18].upper()}"


def generate_session_no() -> str:
    return f"LS{uuid.uuid4().hex[:18].upper()}"


PRESETS = {
    "demo": {
        "enterprises": 20,
        "users_per_enterprise": 8,
        "enterprise_admins_per_enterprise": 1,
        "experts": 30,
        "pairings": 80,
        "tickets": 300,
        "ticket_messages_per_ticket": 4,
        "sessions": 150,
        "messages_per_session": 6,
        "audit_logs": 400,
        "zhipu_logs": 500,
    },
    # 阶段1：搭建基础实体 + 约 2500 工单（总记录约 1 万级）
    "phase1": {
        "enterprises": 30,
        "users_per_enterprise": 6,
        "enterprise_admins_per_enterprise": 1,
        "experts": 25,
        "pairings": 120,
        "tickets": 2500,
        "ticket_messages_per_ticket": 3,
        "sessions": 1000,
        "messages_per_session": 4,
        "audit_logs": 2000,
        "zhipu_logs": 2500,
    },
    # 阶段2：在已有数据上增量追加，累计约 1 万工单
    "phase2": {
        "enterprises": 0,
        "users_per_enterprise": 0,
        "enterprise_admins_per_enterprise": 0,
        "experts": 0,
        "pairings": 0,
        "tickets": 7500,
        "ticket_messages_per_ticket": 3,
        "sessions": 2500,
        "messages_per_session": 4,
        "audit_logs": 5000,
        "zhipu_logs": 6000,
    },
    # 阶段3：继续增量，累计约 5 万工单
    "phase3": {
        "enterprises": 0,
        "users_per_enterprise": 0,
        "enterprise_admins_per_enterprise": 0,
        "experts": 0,
        "pairings": 0,
        "tickets": 40000,
        "ticket_messages_per_ticket": 2,
        "sessions": 8000,
        "messages_per_session": 3,
        "audit_logs": 15000,
        "zhipu_logs": 20000,
    },
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="批量生成 CultureSenseAI Mock 数据")
    parser.add_argument(
        "--preset",
        choices=["demo", "phase1", "phase2", "phase3"],
        help="预设规模：phase1 基础约1万级，phase2/3 需配合 --incremental",
    )
    parser.add_argument(
        "--incremental",
        action="store_true",
        help="增量模式：复用库内已有企业/用户/专家/配对，仅追加业务数据",
    )
    parser.add_argument("--seed", type=int, default=42, help="随机种子，保证可复现")
    parser.add_argument("--enterprises", type=int, default=None, help="企业数量")
    parser.add_argument("--users-per-enterprise", type=int, default=None, help="每个企业普通用户数量")
    parser.add_argument("--enterprise-admins-per-enterprise", type=int, default=None, help="每个企业管理员数量")
    parser.add_argument("--experts", type=int, default=None, help="专家数量")
    parser.add_argument("--pairings", type=int, default=None, help="专家-企业配对数量")
    parser.add_argument("--tickets", type=int, default=None, help="工单数量")
    parser.add_argument("--ticket-messages-per-ticket", type=int, default=None, help="每个工单消息数量")
    parser.add_argument("--sessions", type=int, default=None, help="实时会话数量")
    parser.add_argument("--messages-per-session", type=int, default=None, help="每个会话消息数量")
    parser.add_argument("--audit-logs", type=int, default=None, help="审计日志数量")
    parser.add_argument("--zhipu-logs", type=int, default=None, help="智谱调用日志数量")
    parser.add_argument("--batch-size", type=int, default=1000, help="分批提交大小，大数据量时建议 500~2000")
    args = parser.parse_args()

    base = PRESETS.get(args.preset, PRESETS["demo"]).copy()
    for key, cli_key in [
        ("enterprises", "enterprises"),
        ("users_per_enterprise", "users_per_enterprise"),
        ("enterprise_admins_per_enterprise", "enterprise_admins_per_enterprise"),
        ("experts", "experts"),
        ("pairings", "pairings"),
        ("tickets", "tickets"),
        ("ticket_messages_per_ticket", "ticket_messages_per_ticket"),
        ("sessions", "sessions"),
        ("messages_per_session", "messages_per_session"),
        ("audit_logs", "audit_logs"),
        ("zhipu_logs", "zhipu_logs"),
    ]:
        cli_val = getattr(args, cli_key)
        if cli_val is not None:
            base[key] = cli_val

    for key, val in base.items():
        setattr(args, key, val)

    if args.preset in {"phase2", "phase3"}:
        args.incremental = True

    return args


def random_phone() -> str:
    return f"13{random.randint(100000000, 999999999)}"


def random_word(n: int = 6) -> str:
    return "".join(random.choices(string.ascii_lowercase, k=n))


def create_platform_admin(db) -> User:
    existing = db.query(User).filter(User.is_platform_admin.is_(True), User.is_deleted.is_(False)).first()
    if existing:
        return existing

    admin = User(
        username="platform_admin",
        email="platform_admin@culturesense.ai",
        password_hash=get_mock_password_hash("admin123"),
        enterprise_id=None,
        is_admin=True,
        is_platform_admin=True,
        position="平台管理员",
        status="active",
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)
    return admin


def create_enterprises(db, count: int) -> List[Enterprise]:
    industries = ["人工智能", "电商", "教育", "医疗", "金融", "制造", "物流", "零售", "游戏", "能源"]
    results: List[Enterprise] = []
    start = int(utc_now().timestamp())

    for i in range(count):
        suffix = start + i
        ent = Enterprise(
            name=f"Mock企业_{suffix}",
            description=f"Mock 描述 {i + 1}",
            industry=random.choice(industries),
            scale=random.choice(ENTERPRISE_SCALES),
            status=random.choices(ENTERPRISE_STATUSES, weights=[8, 1, 1], k=1)[0],
            address=f"Mock 城市 {random.randint(1, 50)} 号",
            contact_person=f"联系人{random.randint(1, 999)}",
            contact_phone=random_phone(),
            contact_email=f"contact_{suffix}@mock.ai",
            website=f"https://mock-{suffix}.example.com",
            package_type=random.choice(PACKAGE_TYPES),
            expiry_date=utc_now() + timedelta(days=random.randint(90, 720)),
        )
        db.add(ent)
        results.append(ent)
        if count >= 20 and (i + 1) % max(count // 10, 1) == 0:
            db.flush()
            log_progress("创建企业", i + 1, count)

    db.commit()
    return results


def create_users(
    db,
    enterprises: List[Enterprise],
    users_per_enterprise: int,
    admins_per_enterprise: int,
) -> List[User]:
    users: List[User] = []
    total = len(enterprises) * (admins_per_enterprise + users_per_enterprise)
    created = 0

    for enterprise in enterprises:
        for i in range(admins_per_enterprise):
            suffix = f"{enterprise.id}_admin_{i}_{random_word(4)}"
            user = User(
                username=f"admin_{suffix}",
                email=f"admin_{suffix}@mock.ai",
                password_hash=get_mock_password_hash("admin123"),
                enterprise_id=enterprise.id,
                is_admin=True,
                is_platform_admin=False,
                position="企业管理员",
                status=random.choices(USER_STATUSES, weights=[9, 1, 0], k=1)[0],
                phone=random_phone(),
            )
            db.add(user)
            users.append(user)
            created += 1

        for i in range(users_per_enterprise):
            suffix = f"{enterprise.id}_user_{i}_{random_word(4)}"
            user = User(
                username=f"user_{suffix}",
                email=f"user_{suffix}@mock.ai",
                password_hash=get_mock_password_hash("user123"),
                enterprise_id=enterprise.id,
                is_admin=False,
                is_platform_admin=False,
                position=random.choice(["运营", "产品", "研发", "客服", "销售", "市场"]),
                status=random.choices(USER_STATUSES, weights=[9, 1, 0], k=1)[0],
                phone=random_phone(),
            )
            db.add(user)
            users.append(user)
            created += 1

        db.flush()
        log_progress("创建用户", created, total)

    db.commit()
    return users


def create_experts(db, count: int) -> List[Expert]:
    experts: List[Expert] = []
    expert_users: List[User] = []

    for i in range(count):
        suffix = f"{i}_{random_word(5)}"
        user = User(
            username=f"expert_{suffix}",
            email=f"expert_{suffix}@mock.ai",
            password_hash=get_mock_password_hash("expert123"),
            enterprise_id=None,
            is_admin=False,
            is_platform_admin=False,
            position=random.choice(["技术顾问", "合规顾问", "业务顾问", "财务顾问"]),
            status="active",
            phone=random_phone(),
        )
        db.add(user)
        expert_users.append(user)

    db.flush()
    log_progress("创建专家账号", len(expert_users), count)

    for i, user in enumerate(expert_users):
        picked = random.sample(EXPERT_SPECIALTIES, k=random.randint(1, 3))
        expert = Expert(
            user_id=user.id,
            name=f"专家{i + 1}",
            title=user.position,
            specialties=picked,
            bio=f"Mock 专家简介 {i + 1}",
            status=random.choices(EXPERT_STATUSES, weights=[4, 2, 3, 1], k=1)[0],
            max_concurrent_sessions=random.randint(3, 8),
            current_sessions=0,
            total_tickets_resolved=random.randint(0, 300),
            avg_rating=round(random.uniform(3.6, 5.0), 2),
            total_ratings=random.randint(0, 200),
            avg_response_time_minutes=round(random.uniform(3, 180), 2),
            is_active=True,
        )
        db.add(expert)
        experts.append(expert)
        log_progress("创建专家档案", i + 1, count)

    db.commit()
    return experts


def create_pairings(db, experts: List[Expert], enterprises: List[Enterprise], target_count: int) -> List[ExpertEnterprisePairing]:
    pairs: List[ExpertEnterprisePairing] = []
    seen = set()
    max_pairs = len(experts) * len(enterprises)
    loops = min(target_count, max_pairs)

    while len(seen) < loops:
        expert = random.choice(experts)
        enterprise = random.choice(enterprises)
        key = (expert.id, enterprise.id)
        if key in seen:
            continue
        seen.add(key)
        pair = ExpertEnterprisePairing(
            expert_id=expert.id,
            enterprise_id=enterprise.id,
            status=random.choices(PAIRING_STATUSES, weights=[9, 1], k=1)[0],
            notes=f"Mock 配对 {expert.id}-{enterprise.id}",
        )
        db.add(pair)
        pairs.append(pair)

    db.commit()
    return pairs


def build_enterprise_expert_map(pairings: List[ExpertEnterprisePairing]) -> Dict[int, List[int]]:
    mapping: Dict[int, List[int]] = defaultdict(list)
    for pairing in pairings:
        if pairing.status == "active":
            mapping[pairing.enterprise_id].append(pairing.expert_id)
    return mapping


def pick_expert_for_enterprise(
    enterprise_expert_map: Dict[int, List[int]],
    enterprise_id: int,
) -> Optional[int]:
    matched = enterprise_expert_map.get(enterprise_id)
    if not matched:
        return None
    return random.choice(matched)


def create_tickets(
    db,
    normal_users: List[User],
    enterprise_expert_map: Dict[int, List[int]],
    expert_user_map: Dict[int, int],
    count: int,
    messages_per_ticket: int,
    batch_size: int,
) -> int:
    created = 0

    for batch_start in range(0, count, batch_size):
        batch_end = min(batch_start + batch_size, count)
        batch_tickets: List[Ticket] = []

        for _ in range(batch_start, batch_end):
            owner = random.choice(normal_users)
            assigned_expert_id = pick_expert_for_enterprise(enterprise_expert_map, owner.enterprise_id)
            status = random.choices(TICKET_STATUSES, weights=[3, 2, 1, 2, 2], k=1)[0]
            now = utc_now()
            first_response_at = None
            resolved_at = None
            closed_at = None

            if status in {"in_progress", "waiting", "resolved", "closed"}:
                first_response_at = now - timedelta(hours=random.randint(1, 72))
            if status in {"resolved", "closed"}:
                resolved_at = now - timedelta(hours=random.randint(1, 24))
            if status == "closed":
                closed_at = now - timedelta(hours=random.randint(1, 12))

            ticket = Ticket(
                ticket_no=generate_ticket_no(),
                title=f"Mock工单_{random_word(8)}",
                description=f"Mock问题描述_{random_word(16)}",
                category=random.choice(TICKET_CATEGORIES),
                priority=random.choice(TICKET_PRIORITIES),
                status=status,
                user_id=owner.id,
                enterprise_id=owner.enterprise_id,
                assigned_expert_id=assigned_expert_id,
                attachments=[],
                tags=random.sample(["系统", "数据", "接口", "权限", "告警", "性能"], k=random.randint(0, 3)),
                first_response_at=first_response_at,
                resolved_at=resolved_at,
                closed_at=closed_at,
                satisfaction_rating=random.randint(3, 5) if status in {"resolved", "closed"} and random.random() > 0.5 else None,
                satisfaction_comment="处理及时，问题已解决" if status in {"resolved", "closed"} and random.random() > 0.6 else None,
            )
            db.add(ticket)
            batch_tickets.append(ticket)

        db.flush()

        for ticket in batch_tickets:
            participants = [ticket.user_id]
            if ticket.assigned_expert_id and ticket.assigned_expert_id in expert_user_map:
                participants.append(expert_user_map[ticket.assigned_expert_id])

            for i in range(messages_per_ticket):
                sender_id = random.choice(participants)
                sender_type = "expert" if sender_id != ticket.user_id else "user"
                db.add(TicketMessage(
                    ticket_id=ticket.id,
                    sender_id=sender_id,
                    sender_type=sender_type,
                    content=f"Mock工单消息 {i + 1} - {random_word(12)}",
                    attachments=[],
                    is_internal=(sender_type == "expert" and random.random() > 0.7),
                ))

        db.commit()
        created = batch_end
        log_progress("创建工单及消息", created, count)

    return created


def create_live_sessions(
    db,
    normal_users: List[User],
    enterprise_expert_map: Dict[int, List[int]],
    expert_user_map: Dict[int, int],
    count: int,
    messages_per_session: int,
    batch_size: int,
) -> int:
    created = 0

    for batch_start in range(0, count, batch_size):
        batch_end = min(batch_start + batch_size, count)
        batch_sessions: List[LiveSupportSession] = []

        for _ in range(batch_start, batch_end):
            owner = random.choice(normal_users)
            expert_id = pick_expert_for_enterprise(enterprise_expert_map, owner.enterprise_id)
            status = random.choices(SESSION_STATUSES, weights=[2, 2, 5, 1], k=1)[0]
            started_at = None
            ended_at = None
            duration_seconds = None

            if status in {"active", "ended", "timeout"}:
                started_at = utc_now() - timedelta(minutes=random.randint(1, 600))
            if status in {"ended", "timeout"} and started_at:
                ended_at = started_at + timedelta(minutes=random.randint(3, 120))
                duration_seconds = int((ended_at - started_at).total_seconds())

            if status == "waiting":
                expert_id = None

            session = LiveSupportSession(
                session_no=generate_session_no(),
                user_id=owner.id,
                enterprise_id=owner.enterprise_id,
                expert_id=expert_id,
                status=status,
                subject=f"Mock会话主题_{random_word(6)}",
                category=random.choice(TICKET_CATEGORIES),
                started_at=started_at,
                ended_at=ended_at,
                duration_seconds=duration_seconds,
                satisfaction_rating=random.randint(3, 5) if status == "ended" and random.random() > 0.5 else None,
                satisfaction_comment="整体服务体验良好" if status == "ended" and random.random() > 0.6 else None,
                user_feedback=f"反馈_{random_word(10)}" if random.random() > 0.7 else None,
            )
            db.add(session)
            batch_sessions.append(session)

        db.flush()

        for session in batch_sessions:
            participants = [session.user_id]
            if session.expert_id and session.expert_id in expert_user_map:
                participants.append(expert_user_map[session.expert_id])

            for i in range(messages_per_session):
                sender_id = random.choice(participants)
                sender_type = "expert" if sender_id != session.user_id else "user"
                db.add(LiveSupportMessage(
                    session_id=session.id,
                    sender_id=sender_id,
                    sender_type=sender_type,
                    content=f"Mock会话消息 {i + 1} - {random_word(10)}",
                    message_type=random.choice(MESSAGE_TYPES),
                    attachments=[],
                    is_read=random.random() > 0.2,
                ))

        db.commit()
        created = batch_end
        log_progress("创建实时会话及消息", created, count)

    return created


def create_audit_logs(db, users: List[User], count: int, batch_size: int) -> None:
    actions = ["create", "update", "delete", "login", "logout", "assign", "resolve"]
    resources = ["user", "enterprise", "ticket", "session", "expert", "pairing"]
    for batch_start in range(0, count, batch_size):
        batch_end = min(batch_start + batch_size, count)
        for _ in range(batch_start, batch_end):
            user = random.choice(users)
            db.add(AuditLog(
                user_id=user.id,
                action=random.choice(actions),
                resource_type=random.choice(resources),
                resource_id=random.randint(1, 10000),
                details=f'{{"mock": true, "trace": "{random_word(8)}"}}',
                ip_address=f"10.0.{random.randint(0, 255)}.{random.randint(1, 254)}",
                user_agent="MockAgent/1.0",
            ))
        db.commit()
        log_progress("创建审计日志", batch_end, count)


def create_zhipu_logs(db, users: List[User], count: int, batch_size: int) -> None:
    for batch_start in range(0, count, batch_size):
        batch_end = min(batch_start + batch_size, count)
        for _ in range(batch_start, batch_end):
            user = random.choice(users)
            success = random.random() > 0.1
            prompt_tokens = random.randint(100, 2500)
            completion_tokens = random.randint(50, 2000)
            db.add(ZhipuApiLog(
                user_id=user.id,
                enterprise_id=user.enterprise_id,
                api_type=random.choice(API_TYPES),
                model=random.choice(API_MODELS),
                request_content=f'{{"prompt":"{random_word(12)}"}}',
                response_content=f'{{"result":"{random_word(20)}"}}' if success else None,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=prompt_tokens + completion_tokens,
                request_id=f"req_{random_word(16)}",
                status="success" if success else "error",
                error_message=None if success else "mock timeout",
                duration_ms=random.randint(80, 5000),
                ip_address=f"172.16.{random.randint(0, 255)}.{random.randint(1, 254)}",
                user_agent="MockAgent/1.0",
            ))
        db.commit()
        log_progress("创建智谱调用日志", batch_end, count)


def load_existing_context(db):
    enterprises = db.query(Enterprise).filter(Enterprise.is_deleted.is_(False)).all()
    users = db.query(User).filter(User.is_deleted.is_(False)).all()
    experts = db.query(Expert).filter(Expert.is_active.is_(True)).all()
    pairings = db.query(ExpertEnterprisePairing).filter(ExpertEnterprisePairing.status == "active").all()
    normal_users = [
        u for u in users
        if not u.is_admin and not u.is_platform_admin and u.enterprise_id
    ]
    platform_admin = db.query(User).filter(User.is_platform_admin.is_(True), User.is_deleted.is_(False)).first()
    return enterprises, users, experts, pairings, normal_users, platform_admin


def ensure_dashboards(db, enterprises: List[Enterprise]) -> None:
    total = len(enterprises)
    for index, enterprise in enumerate(enterprises, start=1):
        dashboard = (
            db.query(EnterpriseDashboard)
            .filter(EnterpriseDashboard.enterprise_id == enterprise.id)
            .first()
        )
        if not dashboard:
            dashboard = EnterpriseDashboard(enterprise_id=enterprise.id)
            db.add(dashboard)
            db.flush()

        dashboard.total_impressions = float(random.randint(2_000_000, 80_000_000))
        dashboard.impressions_change = round(random.uniform(-15, 35), 2)
        dashboard.avg_ctr = round(random.uniform(0.8, 6.8), 2)
        dashboard.ctr_change = round(random.uniform(-3, 3), 2)
        dashboard.est_gmv = float(random.randint(80_000, 3_000_000))
        dashboard.gmv_change = round(random.uniform(-12, 28), 2)
        dashboard.risk_intercepted = random.randint(0, 80)
        dashboard.traffic_trend = [
            {"day": day, "value": random.randint(500_000, 5_000_000)}
            for day in ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        ]
        dashboard.category_sales = [
            {"name": name, "value": random.randint(100, 2000)}
            for name in ["Skincare", "Makeup", "Body", "Hair", "Fragrance"]
        ]
        log_progress("更新企业 Dashboard", index, total)
    db.commit()


def main() -> None:
    args = parse_args()
    random.seed(args.seed)
    setup_quiet_logging()

    Base.metadata.create_all(bind=create_engine(get_database_url(), echo=False))
    db = create_script_session()

    try:
        print("开始生成 Mock 数据...", flush=True)
        platform_admin = create_platform_admin(db)

        if args.incremental:
            enterprises, users, experts, pairings, normal_users, existing_admin = load_existing_context(db)
            if existing_admin:
                platform_admin = existing_admin
            if not normal_users:
                raise RuntimeError("增量模式需要已有普通用户，请先执行 --preset phase1")
            if args.enterprises:
                new_enterprises = create_enterprises(db, args.enterprises)
                new_users = create_users(
                    db,
                    enterprises=new_enterprises,
                    users_per_enterprise=args.users_per_enterprise,
                    admins_per_enterprise=args.enterprise_admins_per_enterprise,
                )
                enterprises.extend(new_enterprises)
                users.extend(new_users)
                normal_users.extend(
                    u for u in new_users if not u.is_admin and not u.is_platform_admin and u.enterprise_id
                )
            if args.experts:
                new_experts = create_experts(db, args.experts)
                experts.extend(new_experts)
            if args.pairings:
                new_pairings = create_pairings(db, experts, enterprises, args.pairings)
                pairings.extend(new_pairings)
        else:
            print(f"[进度] 创建企业: 0/{args.enterprises}", flush=True)
            enterprises = create_enterprises(db, args.enterprises)
            log_progress("创建企业", len(enterprises), args.enterprises)
            users = create_users(
                db,
                enterprises=enterprises,
                users_per_enterprise=args.users_per_enterprise,
                admins_per_enterprise=args.enterprise_admins_per_enterprise,
            )
            experts = create_experts(db, args.experts)
            pairings = create_pairings(db, experts, enterprises, args.pairings)
            normal_users = [u for u in users if not u.is_admin and not u.is_platform_admin and u.enterprise_id]

        enterprise_expert_map = build_enterprise_expert_map(pairings)
        expert_user_map = {e.id: e.user_id for e in db.query(Expert).all()}

        ticket_count = create_tickets(
            db,
            normal_users=normal_users,
            enterprise_expert_map=enterprise_expert_map,
            expert_user_map=expert_user_map,
            count=args.tickets,
            messages_per_ticket=args.ticket_messages_per_ticket,
            batch_size=args.batch_size,
        )
        session_count = create_live_sessions(
            db,
            normal_users=normal_users,
            enterprise_expert_map=enterprise_expert_map,
            expert_user_map=expert_user_map,
            count=args.sessions,
            messages_per_session=args.messages_per_session,
            batch_size=args.batch_size,
        )
        ensure_dashboards(db, enterprises)

        log_users = db.query(User).filter(User.is_deleted.is_(False)).all()
        create_audit_logs(db, log_users, args.audit_logs, args.batch_size)
        create_zhipu_logs(db, log_users, args.zhipu_logs, args.batch_size)

        total_tickets = db.query(Ticket).filter(Ticket.is_deleted.is_(False)).count()
        total_sessions = db.query(LiveSupportSession).count()

        print("Mock 数据生成完成:")
        if args.preset:
            print(f"- 预设: {args.preset}" + (" (增量)" if args.incremental else ""))
        print(f"- 本次新增工单: {ticket_count}")
        print(f"- 本次新增实时会话: {session_count}")
        print(f"- 本次新增审计日志: {args.audit_logs}")
        print(f"- 本次新增智谱调用日志: {args.zhipu_logs}")
        print(f"- 库内工单总量: {total_tickets}")
        print(f"- 库内会话总量: {total_sessions}")
        print("默认账号: platform_admin / admin123")
    finally:
        db.close()


if __name__ == "__main__":
    main()
