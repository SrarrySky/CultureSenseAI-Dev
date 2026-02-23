import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.db.session import engine, Base, SessionLocal
from app.db.models import User, Enterprise, Expert, ExpertEnterprisePairing, Ticket, TicketMessage
from datetime import datetime, timedelta
import bcrypt
import random

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def init_database():
    print("正在删除旧的数据库表...")
    Base.metadata.drop_all(bind=engine)
    print("旧表删除完成！")
    
    print("正在创建数据库表...")
    Base.metadata.create_all(bind=engine)
    print("数据库表创建成功！")

def create_initial_data():
    db = SessionLocal()
    try:
        existing_admin = db.query(User).filter(User.is_platform_admin == True).first()
        if existing_admin:
            print("平台管理员已存在，跳过初始化")
            return
        
        print("正在创建初始数据...")
        
        enterprises_data = [
            {
                "name": "智云科技有限公司",
                "description": "专注于人工智能和云计算技术的创新企业",
                "industry": "人工智能",
                "scale": "501-1000",
                "status": "active",
                "address": "北京市海淀区中关村科技园区",
                "contact_person": "张伟",
                "contact_phone": "13800138001",
                "contact_email": "contact@zhiyun.com",
                "website": "https://www.zhiyun.com",
                "package_type": "旗舰版"
            },
            {
                "name": "星辰电商集团",
                "description": "领先的电子商务平台运营商",
                "industry": "电子商务",
                "scale": "1000+",
                "status": "active",
                "address": "上海市浦东新区张江高科技园区",
                "contact_person": "李明",
                "contact_phone": "13800138002",
                "contact_email": "contact@xingchen.com",
                "website": "https://www.xingchen.com",
                "package_type": "旗舰版"
            },
            {
                "name": "绿源环保科技",
                "description": "环保技术研发与应用服务商",
                "industry": "环保",
                "scale": "51-200",
                "status": "active",
                "address": "深圳市南山区科技园",
                "contact_person": "王芳",
                "contact_phone": "13800138003",
                "contact_email": "contact@lvyuan.com",
                "website": "https://www.lvyuan.com",
                "package_type": "企业版"
            },
            {
                "name": "康健医疗科技",
                "description": "医疗健康领域的技术解决方案提供商",
                "industry": "医疗健康",
                "scale": "201-500",
                "status": "active",
                "address": "广州市天河区珠江新城",
                "contact_person": "陈静",
                "contact_phone": "13800138004",
                "contact_email": "contact@kangjian.com",
                "website": "https://www.kangjian.com",
                "package_type": "企业版"
            },
            {
                "name": "博学教育咨询",
                "description": "在线教育与职业培训服务商",
                "industry": "教育",
                "scale": "1-50",
                "status": "active",
                "address": "杭州市西湖区文三路",
                "contact_person": "赵强",
                "contact_phone": "13800138005",
                "contact_email": "contact@boxue.com",
                "website": "https://www.boxue.com",
                "package_type": "基础版"
            },
            {
                "name": "金信金融服务",
                "description": "金融科技与投资咨询服务",
                "industry": "金融",
                "scale": "51-200",
                "status": "inactive",
                "address": "北京市朝阳区金融街",
                "contact_person": "孙丽",
                "contact_phone": "13800138006",
                "contact_email": "contact@jinxin.com",
                "website": "https://www.jinxin.com",
                "package_type": "企业版"
            }
        ]
        
        enterprises = []
        for ent_data in enterprises_data:
            enterprise = Enterprise(
                name=ent_data["name"],
                description=ent_data["description"],
                industry=ent_data["industry"],
                scale=ent_data["scale"],
                status=ent_data["status"],
                address=ent_data["address"],
                contact_person=ent_data["contact_person"],
                contact_phone=ent_data["contact_phone"],
                contact_email=ent_data["contact_email"],
                website=ent_data["website"],
                package_type=ent_data["package_type"],
                expiry_date=datetime.utcnow() + timedelta(days=random.randint(180, 365))
            )
            db.add(enterprise)
            db.commit()
            db.refresh(enterprise)
            enterprises.append(enterprise)
            print(f"创建企业: {enterprise.name} (ID: {enterprise.id})")
        
        platform_admin = User(
            username="platform_admin",
            email="platform_admin@culturesense.ai",
            password_hash=hash_password("admin123"),
            enterprise_id=None,
            is_admin=True,
            is_platform_admin=True,
            position="平台管理员",
            status="active"
        )
        db.add(platform_admin)
        db.commit()
        db.refresh(platform_admin)
        print(f"创建平台管理员: {platform_admin.username} (ID: {platform_admin.id})")
        
        admin_users = [
            {"username": "admin_zhiyun", "email": "admin@zhiyun.com", "enterprise_id": enterprises[0].id, "position": "技术总监"},
            {"username": "admin_xingchen", "email": "admin@xingchen.com", "enterprise_id": enterprises[1].id, "position": "运营总监"},
            {"username": "admin_lvyuan", "email": "admin@lvyuan.com", "enterprise_id": enterprises[2].id, "position": "总经理"},
            {"username": "admin_kangjian", "email": "admin@kangjian.com", "enterprise_id": enterprises[3].id, "position": "CTO"},
            {"username": "admin_boxue", "email": "admin@boxue.com", "enterprise_id": enterprises[4].id, "position": "产品经理"},
        ]
        
        enterprise_admins = []
        for admin_data in admin_users:
            admin = User(
                username=admin_data["username"],
                email=admin_data["email"],
                password_hash=hash_password("admin123"),
                enterprise_id=admin_data["enterprise_id"],
                is_admin=True,
                is_platform_admin=False,
                position=admin_data["position"],
                status="active"
            )
            db.add(admin)
            db.commit()
            db.refresh(admin)
            enterprise_admins.append(admin)
            print(f"创建企业管理员: {admin.username} (ID: {admin.id})")
        
        normal_users = [
            {"username": "user_zhang", "email": "zhang@zhiyun.com", "enterprise_id": enterprises[0].id, "position": "软件工程师"},
            {"username": "user_li", "email": "li@xingchen.com", "enterprise_id": enterprises[1].id, "position": "运营专员"},
            {"username": "user_wang", "email": "wang@lvyuan.com", "enterprise_id": enterprises[2].id, "position": "技术支持"},
            {"username": "user_chen", "email": "chen@kangjian.com", "enterprise_id": enterprises[3].id, "position": "产品经理"},
            {"username": "user_zhao", "email": "zhao@boxue.com", "enterprise_id": enterprises[4].id, "position": "课程顾问"},
            {"username": "user_sun", "email": "sun@zhiyun.com", "enterprise_id": enterprises[0].id, "position": "数据分析师"},
            {"username": "user_zhou", "email": "zhou@xingchen.com", "enterprise_id": enterprises[1].id, "position": "客服专员"},
        ]
        
        users = []
        for user_data in normal_users:
            user = User(
                username=user_data["username"],
                email=user_data["email"],
                password_hash=hash_password("user123"),
                enterprise_id=user_data["enterprise_id"],
                is_admin=False,
                is_platform_admin=False,
                position=user_data["position"],
                status="active"
            )
            db.add(user)
            db.commit()
            db.refresh(user)
            users.append(user)
            print(f"创建普通用户: {user.username} (ID: {user.id})")
        
        experts_data = [
            {
                "username": "expert_liu",
                "email": "liu@culturesense.ai",
                "name": "刘博士",
                "title": "首席技术顾问",
                "specialties": ["technical", "business"],
                "bio": "15年软件开发经验，专注于企业架构设计和技术咨询",
                "status": "online"
            },
            {
                "username": "expert_huang",
                "email": "huang@culturesense.ai",
                "name": "黄教授",
                "title": "业务战略专家",
                "specialties": ["business", "compliance"],
                "bio": "资深企业管理顾问，擅长战略规划和业务流程优化",
                "status": "online"
            },
            {
                "username": "expert_wu",
                "email": "wu@culturesense.ai",
                "name": "吴律师",
                "title": "合规顾问",
                "specialties": ["compliance", "hr"],
                "bio": "执业律师，专注于企业合规和劳动法务",
                "status": "busy"
            },
            {
                "username": "expert_zheng",
                "email": "zheng@culturesense.ai",
                "name": "郑总监",
                "title": "人力资源专家",
                "specialties": ["hr", "general"],
                "bio": "10年人力资源管理经验，擅长组织发展和人才战略",
                "status": "online"
            },
            {
                "username": "expert_feng",
                "email": "feng@culturesense.ai",
                "name": "冯经理",
                "title": "财务顾问",
                "specialties": ["finance", "business"],
                "bio": "注册会计师，专注于财务管理和企业融资",
                "status": "away"
            },
            {
                "username": "expert_xu",
                "email": "xu@culturesense.ai",
                "name": "徐工程师",
                "title": "技术支持专家",
                "specialties": ["technical", "general"],
                "bio": "全栈开发工程师，擅长系统运维和问题排查",
                "status": "offline"
            }
        ]
        
        experts = []
        for exp_data in experts_data:
            expert_user = User(
                username=exp_data["username"],
                email=exp_data["email"],
                password_hash=hash_password("expert123"),
                enterprise_id=None,
                is_admin=False,
                is_platform_admin=False,
                position=exp_data["title"],
                status="active"
            )
            db.add(expert_user)
            db.commit()
            db.refresh(expert_user)
            
            expert = Expert(
                user_id=expert_user.id,
                name=exp_data["name"],
                title=exp_data["title"],
                specialties=exp_data["specialties"],
                bio=exp_data["bio"],
                status=exp_data["status"],
                max_concurrent_sessions=5,
                current_sessions=0,
                total_tickets_resolved=random.randint(50, 200),
                avg_rating=round(random.uniform(4.5, 5.0), 1),
                total_ratings=random.randint(30, 100),
                is_active=True
            )
            db.add(expert)
            db.commit()
            db.refresh(expert)
            experts.append(expert)
            print(f"创建专家: {expert.name} (ID: {expert.id})")
        
        pairings_data = [
            {"expert_id": 0, "enterprise_id": 0, "status": "active", "notes": "技术支持专属配对"},
            {"expert_id": 0, "enterprise_id": 2, "status": "active", "notes": "环保科技技术支持"},
            {"expert_id": 1, "enterprise_id": 1, "status": "active", "notes": "电商业务咨询"},
            {"expert_id": 1, "enterprise_id": 3, "status": "active", "notes": "医疗健康业务规划"},
            {"expert_id": 2, "enterprise_id": 0, "status": "active", "notes": "合规咨询"},
            {"expert_id": 2, "enterprise_id": 5, "status": "inactive", "notes": "金融合规（暂停）"},
            {"expert_id": 3, "enterprise_id": 4, "status": "active", "notes": "教育行业人力资源"},
            {"expert_id": 4, "enterprise_id": 5, "status": "active", "notes": "金融财务咨询"},
            {"expert_id": 5, "enterprise_id": 1, "status": "active", "notes": "电商技术支持"},
        ]
        
        for pair_data in pairings_data:
            pairing = ExpertEnterprisePairing(
                expert_id=experts[pair_data["expert_id"]].id,
                enterprise_id=enterprises[pair_data["enterprise_id"]].id,
                status=pair_data["status"],
                notes=pair_data["notes"]
            )
            db.add(pairing)
        db.commit()
        print(f"创建专家-企业配对: {len(pairings_data)} 条")
        
        print("\n初始数据创建成功！")
        
    except Exception as e:
        print(f"创建初始数据时出错: {e}")
        import traceback
        traceback.print_exc()
        db.rollback()
        raise
    finally:
        db.close()

def main():
    print("=" * 50)
    print("CultureSenseAI 数据库初始化")
    print("=" * 50)
    
    init_database()
    create_initial_data()
    
    print("\n数据库初始化完成！")

if __name__ == "__main__":
    main()
