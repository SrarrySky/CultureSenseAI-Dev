from app.db.session import engine, Base
from app.db.models import User, Enterprise

# 创建所有表
Base.metadata.create_all(bind=engine)
print("数据库表创建成功！")
