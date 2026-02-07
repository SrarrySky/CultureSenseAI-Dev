from fastapi import FastAPI, Depends, HTTPException, status, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.logging import setup_logging
from app.api import api_router, API_V1_STR
from app.api.deps import get_current_active_user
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
        "admin": {"password": "admin123", "is_admin": True},
        "user": {"password": "user123", "is_admin": False}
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

@app.get("/health")
def health_check():
    """健康检查端点"""
    return {"status": "ok", "message": "CultureSenseAI API is running"}
