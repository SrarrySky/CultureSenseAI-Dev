from fastapi import FastAPI, Depends, HTTPException, status, Request
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.templating import Jinja2Templates
from app.core.config import settings
from app.core.logging import setup_logging
from app.api import api_router, API_V1_STR
from app.api.deps import get_current_active_user
from app.db.session import get_db
from app.db.crud import crud_enterprise
from app.schemas.enterprise import EnterpriseResponse
from sqlalchemy.orm import Session
import os

# 初始化日志
setup_logging()

# 创建FastAPI实例
app = FastAPI(
    title=settings.PROJECT_NAME,
    debug=settings.DEBUG,
    openapi_url=f"{API_V1_STR}/openapi.json"
)

# 配置CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 配置模板引擎
templates = Jinja2Templates(directory=settings.HTML_DIR)

# 挂载静态文件服务
app.mount("/static", StaticFiles(directory=settings.STATIC_DIR), name="static")

# 挂载API路由
app.include_router(api_router, prefix=API_V1_STR)

@app.get("/login", response_class=HTMLResponse)
def login_page():
    """登录页面"""
    html_path = os.path.join(settings.HTML_DIR, "login.html")
    with open(html_path, "r", encoding="utf-8") as f:
        html_content = f.read()
    return html_content

@app.post("/login")
async def login(request: Request):
    """登录处理"""
    import json
    from fastapi.security import OAuth2PasswordRequestForm
    from app.api.v1.endpoints.users import login as login_endpoint
    
    # 解析表单数据
    form_data = await request.form()
    username = form_data.get("username")
    password = form_data.get("password")
    
    # 验证用户名和密码（简化版，硬编码两个用户）
    # admin用户是管理员，user用户是普通用户
    valid_users = {
        "admin": {"password": "admin123", "is_admin": True, "is_platform_admin": False, "enterprise_id": 1},
        "user": {"password": "user123", "is_admin": False, "is_platform_admin": False, "enterprise_id": 1}
    }
    
    if username not in valid_users or valid_users[username]["password"] != password:
        # 登录失败，重定向回登录页面并显示错误信息
        html_path = os.path.join(settings.HTML_DIR, "login.html")
        with open(html_path, "r", encoding="utf-8") as f:
            html_content = f.read()
        # 替换错误信息占位符，显示错误信息
        html_content = html_content.replace('<div class="error-message" style="display: none;"></div>', '<div class="error-message">Incorrect username or password</div>')
        return HTMLResponse(content=html_content)
    
    # 登录成功，重定向到主页
    response = RedirectResponse(url="/", status_code=status.HTTP_302_FOUND)
    
    # 设置登录状态（简化版，使用cookie存储用户信息）
    # 在生产环境中，应该使用JWT令牌
    response.set_cookie(key="username", value=username, httponly=True)
    
    # 设置管理员状态（不使用httponly，让JavaScript可以访问）
    is_admin = "true" if valid_users[username]["is_admin"] else "false"
    response.set_cookie(key="is_admin", value=is_admin, httponly=False)
    
    # 设置平台管理员状态
    is_platform_admin = "true" if valid_users[username].get("is_platform_admin", False) else "false"
    response.set_cookie(key="is_platform_admin", value=is_platform_admin, httponly=False)
    
    # 设置企业ID
    enterprise_id = str(valid_users[username]["enterprise_id"])
    response.set_cookie(key="enterprise_id", value=enterprise_id, httponly=False)
    
    return response

@app.get("/platform/login", response_class=HTMLResponse)
def platform_login_page():
    """平台管理员登录页面"""
    html_path = os.path.join(settings.HTML_DIR, "login.html")
    with open(html_path, "r", encoding="utf-8") as f:
        html_content = f.read()
    # 修改页面标题和提示信息
    html_content = html_content.replace("<title>Login | CultureSense AI</title>", "<title>平台管理员登录 | CultureSense AI</title>")
    html_content = html_content.replace("<h2>Sign In</h2>", "<h2>平台管理员登录</h2>")
    html_content = html_content.replace("action=\"/login\"", "action=\"/platform/login\"")
    return html_content

@app.post("/platform/login")
async def platform_login(request: Request):
    """平台管理员登录处理"""
    # 解析表单数据
    form_data = await request.form()
    username = form_data.get("username")
    password = form_data.get("password")
    
    # 验证用户名和密码（简化版，硬编码平台管理员用户）
    # platform_admin用户是平台管理员
    valid_platform_users = {
        "platform_admin": {"password": "plat123", "is_admin": True, "is_platform_admin": True, "enterprise_id": 0}
    }
    
    if username not in valid_platform_users or valid_platform_users[username]["password"] != password:
        # 登录失败，重定向回平台管理员登录页面并显示错误信息
        html_path = os.path.join(settings.HTML_DIR, "login.html")
        with open(html_path, "r", encoding="utf-8") as f:
            html_content = f.read()
        # 修改页面标题和提示信息
        html_content = html_content.replace("<title>Login | CultureSense AI</title>", "<title>平台管理员登录 | CultureSense AI</title>")
        html_content = html_content.replace("<h2>Sign In</h2>", "<h2>平台管理员登录</h2>")
        html_content = html_content.replace("action=\"/login\"", "action=\"/platform/login\"")
        # 替换错误信息占位符，显示错误信息
        html_content = html_content.replace('<div class="error-message" style="display: none;"></div>', '<div class="error-message">Incorrect username or password</div>')
        return HTMLResponse(content=html_content)
    
    # 登录成功，重定向到平台管理后台
    response = RedirectResponse(url="/admin/dashboard", status_code=status.HTTP_302_FOUND)
    
    # 设置登录状态（简化版，使用cookie存储用户信息）
    # 在生产环境中，应该使用JWT令牌
    response.set_cookie(key="username", value=username, httponly=True)
    
    # 设置管理员状态
    is_admin = "true" if valid_platform_users[username]["is_admin"] else "false"
    response.set_cookie(key="is_admin", value=is_admin, httponly=False)
    
    # 设置平台管理员状态
    is_platform_admin = "true" if valid_platform_users[username]["is_platform_admin"] else "false"
    response.set_cookie(key="is_platform_admin", value=is_platform_admin, httponly=False)
    
    # 设置企业ID（平台管理员企业ID为0）
    enterprise_id = str(valid_platform_users[username]["enterprise_id"])
    response.set_cookie(key="enterprise_id", value=enterprise_id, httponly=False)
    
    return response

@app.get("/", response_class=HTMLResponse)
def root(request: Request):
    """根路径，返回CultureSenseAI.html页面"""
    # 检查用户是否已登录（简化版，检查cookie）
    # 在生产环境中，应该验证JWT令牌
    username = request.cookies.get("username")
    if not username:
        # 用户未登录，重定向到登录页面
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
    
    try:
        html_path = os.path.join(settings.HTML_DIR, "CultureSenseAI.html")
        with open(html_path, "r", encoding="utf-8") as f:
            html_content = f.read()
        
        # 获取is_admin信息
        is_admin = request.cookies.get("is_admin", "false")
        
        # 在HTML中注入is_admin信息
        # 在</head>标签之前添加一个script标签
        script_tag = f'<script>window.isAdmin = {is_admin};</script>'
        html_content = html_content.replace('</head>', script_tag + '</head>')
        
        return html_content
    except FileNotFoundError:
        # 当CultureSenseAI.html文件不存在时，返回一个简单的HTML页面
        return """
        <!DOCTYPE html>
        <html lang="zh-CN">
        <head>
            <meta charset="UTF-8" />
            <meta name="viewport" content="width=device-width, initial-scale=1.0" />
            <title>CultureSense AI | Enterprise Console</title>
        </head>
        <body>
            <div style="text-align: center; padding: 100px;">
                <h1>CultureSense AI</h1>
                <p>Welcome to CultureSense AI Enterprise Console</p>
                <p style="color: #999;">CultureSenseAI.html file not found. Please make sure the file exists in the pages directory.</p>
            </div>
        </body>
        </html>
        """

@app.get("/logout")
def logout():
    """登出处理"""
    response = RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
    # 清除登录状态
    response.delete_cookie(key="username")
    response.delete_cookie(key="is_admin")
    response.delete_cookie(key="is_platform_admin")
    response.delete_cookie(key="enterprise_id")
    return response

@app.get("/platform/logout")
def platform_logout():
    """平台管理员登出处理"""
    response = RedirectResponse(url="/platform/login", status_code=status.HTTP_302_FOUND)
    # 清除登录状态
    response.delete_cookie(key="username")
    response.delete_cookie(key="is_admin")
    response.delete_cookie(key="is_platform_admin")
    response.delete_cookie(key="enterprise_id")
    return response

@app.get("/admin", response_class=HTMLResponse)
def admin_page(request: Request):
    """管理员页面，只有企业管理员可以访问"""
    # 检查用户是否已登录
    username = request.cookies.get("username")
    if not username:
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
    
    # 检查用户是否为企业管理员
    is_admin = request.cookies.get("is_admin")
    if is_admin != "true":
        # 非管理员用户，重定向到主页
        return RedirectResponse(url="/", status_code=status.HTTP_302_FOUND)
    
    try:
        html_path = os.path.join(settings.HTML_DIR, "admin.html")
        with open(html_path, "r", encoding="utf-8") as f:
            html_content = f.read()
        return html_content
    except FileNotFoundError:
        # 当admin.html文件不存在时，返回一个简单的HTML页面
        return """
        <!DOCTYPE html>
        <html lang="zh-CN">
        <head>
            <meta charset="UTF-8" />
            <meta name="viewport" content="width=device-width, initial-scale=1.0" />
            <title>管理员页面 | CultureSense AI</title>
        </head>
        <body>
            <div style="text-align: center; padding: 100px;">
                <h1>管理员页面</h1>
                <p>Welcome to CultureSense AI Admin Console</p>
                <p style="color: #999;">admin.html file not found. Please make sure the file exists in the pages directory.</p>
            </div>
        </body>
        </html>
        """

@app.get("/admin/dashboard", response_class=HTMLResponse)
def admin_dashboard_page(request: Request):
    """平台管理后台页面，只有平台管理员可以访问"""
    # 检查用户是否已登录
    username = request.cookies.get("username")
    if not username:
        return RedirectResponse(url="/platform/login", status_code=status.HTTP_302_FOUND)
    
    # 检查用户是否为平台管理员
    is_platform_admin = request.cookies.get("is_platform_admin")
    if is_platform_admin != "true":
        # 非平台管理员用户，重定向到主页
        return RedirectResponse(url="/", status_code=status.HTTP_302_FOUND)
    
    try:
        html_path = os.path.join(settings.HTML_DIR, "admin_dashboard.html")
        with open(html_path, "r", encoding="utf-8") as f:
            html_content = f.read()
        return html_content
    except FileNotFoundError:
        # 当admin_dashboard.html文件不存在时，返回一个简单的HTML页面
        return """
        <!DOCTYPE html>
        <html lang="zh-CN">
        <head>
            <meta charset="UTF-8" />
            <meta name="viewport" content="width=device-width, initial-scale=1.0" />
            <title>平台管理后台 | CultureSense AI</title>
        </head>
        <body>
            <div style="text-align: center; padding: 100px;">
                <h1>平台管理后台</h1>
                <p>Welcome to CultureSense AI Platform Admin Console</p>
                <p style="color: #999;">admin_dashboard.html file not found. Please make sure the file exists in the pages directory.</p>
                <p><a href="/platform/logout">退出登录</a></p>
            </div>
        </body>
        </html>
        """

@app.get("/api/enterprise", response_model=EnterpriseResponse)
def get_enterprise_info(
    db: Session = Depends(get_db)
):
    """获取企业信息（简化版，返回默认企业信息）"""
    # 简化版，返回固定的企业信息
    # 在生产环境中，应该从cookie中获取企业ID，然后查询数据库
    enterprise_data = {
        "id": 1,
        "name": "示例企业",
        "description": "这是一家专注于AI技术的创新企业",
        "industry": "人工智能",
        "scale": "51-200",
        "status": "active",
        "address": "北京市朝阳区科技园区",
        "contact_person": "张三",
        "contact_phone": "13800138000",
        "contact_email": "contact@example.com",
        "website": "https://www.example.com",
        "package_type": "企业版",
        "expiry_date": "2025-01-01",
        "created_at": "2024-01-01",
        "updated_at": "2024-01-01"
    }
    return enterprise_data

@app.get("/api/users")
def get_users_info():
    """获取用户列表（简化版，返回默认用户列表）"""
    # 简化版，返回固定的用户列表
    # 在生产环境中，应该从数据库中查询用户列表
    users_data = [
        {"id": 1, "username": "admin", "email": "admin@example.com", "position": "企业管理员", "is_admin": True, "created_at": "2024-01-01"},
        {"id": 2, "username": "user1", "email": "user1@example.com", "position": "市场经理", "is_admin": False, "created_at": "2024-01-02"},
        {"id": 3, "username": "user2", "email": "user2@example.com", "position": "产品经理", "is_admin": False, "created_at": "2024-01-03"},
        {"id": 4, "username": "user3", "email": "user3@example.com", "position": "数据分析师", "is_admin": False, "created_at": "2024-01-04"},
        {"id": 5, "username": "user4", "email": "user4@example.com", "position": "运营专员", "is_admin": False, "created_at": "2024-01-05"}
    ]
    return users_data

@app.get("/api/stats")
def get_stats_info():
    """获取统计信息（简化版，返回默认统计信息）"""
    # 简化版，返回固定的统计信息
    # 在生产环境中，应该从数据库中计算统计信息
    stats_data = {
        "totalUsers": 25,
        "activeUsers": 18,
        "adminCount": 3,
        "inactiveUsers": 7
    }
    return stats_data

@app.get("/health")
def health_check():
    """健康检查端点"""
    return {"status": "ok", "message": "CultureSenseAI API is running"}

@app.get("/api_test")
def api_test_page(request: Request):
    """API测试页面"""
    try:
        # 获取API数据
        enterprise_data = {
            "name": "示例企业",
            "description": "这是一家专注于AI技术的创新企业",
            "industry": "人工智能",
            "scale": "51-200",
            "status": "active",
            "address": "北京市朝阳区科技园区",
            "contact_person": "张三",
            "contact_phone": "13800138000",
            "contact_email": "contact@example.com",
            "website": "https://www.example.com",
            "package_type": "企业版",
            "expiry_date": "2025-01-01",
            "id": 1,
            "created_at": "2024-01-01",
            "updated_at": "2024-01-01"
        }
        
        users_data = [
            {"id": 1, "username": "admin", "email": "admin@example.com", "position": "企业管理员", "is_admin": True, "created_at": "2024-01-01"},
            {"id": 2, "username": "user1", "email": "user1@example.com", "position": "市场经理", "is_admin": False, "created_at": "2024-01-02"},
            {"id": 3, "username": "user2", "email": "user2@example.com", "position": "产品经理", "is_admin": False, "created_at": "2024-01-03"},
            {"id": 4, "username": "user3", "email": "user3@example.com", "position": "数据分析师", "is_admin": False, "created_at": "2024-01-04"},
            {"id": 5, "username": "user4", "email": "user4@example.com", "position": "运营专员", "is_admin": False, "created_at": "2024-01-05"}
        ]
        
        stats_data = {
            "totalUsers": 25,
            "activeUsers": 18,
            "adminCount": 3,
            "inactiveUsers": 7
        }
        
        return templates.TemplateResponse("api_test.html", {
            "request": request,
            "enterprise_data": enterprise_data,
            "users_data": users_data,
            "stats_data": stats_data,
            "error": None
        })
    except Exception as e:
        return templates.TemplateResponse("api_test.html", {
            "request": request,
            "enterprise_data": {},
            "users_data": [],
            "stats_data": {},
            "error": str(e)
        })
