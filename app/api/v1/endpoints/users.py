from fastapi import APIRouter

router = APIRouter()

@router.get("/users")
def get_users():
    """获取用户列表（示例）"""
    return {"users": []}

@router.post("/users")
def create_user():
    """创建用户（示例）"""
    return {"message": "User created"}
