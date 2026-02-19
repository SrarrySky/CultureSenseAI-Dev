import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.db.session import engine, Base, SessionLocal
from app.db.models import User, Enterprise, ZhipuApiLog
from datetime import datetime, timedelta
import bcrypt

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
        
        enterprise = Enterprise(
            name="示例企业",
            description="这是一家专注于AI技术的创新企业",
            industry="人工智能",
            scale="51-200",
            status="active",
            address="北京市朝阳区科技园区",
            contact_person="张三",
            contact_phone="13800138000",
            contact_email="contact@example.com",
            website="https://www.example.com",
            package_type="企业版",
            expiry_date=datetime.utcnow() + timedelta(days=365)
        )
        db.add(enterprise)
        db.commit()
        db.refresh(enterprise)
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
        
        enterprise_admin = User(
            username="admin",
            email="admin@example.com",
            password_hash=hash_password("admin123"),
            enterprise_id=enterprise.id,
            is_admin=True,
            is_platform_admin=False,
            position="企业管理员",
            status="active"
        )
        db.add(enterprise_admin)
        db.commit()
        db.refresh(enterprise_admin)
        print(f"创建企业管理员: {enterprise_admin.username} (ID: {enterprise_admin.id})")
        
        test_user = User(
            username="user",
            email="user@example.com",
            password_hash=hash_password("user123"),
            enterprise_id=enterprise.id,
            is_admin=False,
            is_platform_admin=False,
            position="普通员工",
            status="active"
        )
        db.add(test_user)
        db.commit()
        db.refresh(test_user)
        print(f"创建测试用户: {test_user.username} (ID: {test_user.id})")
        
        print("\n初始数据创建成功！")
        print("=" * 50)
        print("登录信息:")
        print(f"  平台管理员: platform_admin / admin123")
        print(f"  企业管理员: admin / admin123")
        print(f"  普通用户: user / user123")
        print("=" * 50)
        
    except Exception as e:
        print(f"创建初始数据时出错: {e}")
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
