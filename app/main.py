from fastapi import FastAPI, Depends, HTTPException, status, Request
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.templating import Jinja2Templates
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.config import settings
from app.core.logging import setup_logging
from app.core.middleware import (
    RequestLoggingMiddleware,
    ErrorHandlerMiddleware,
    validation_exception_handler,
    http_exception_handler,
    login_rate_limiter
)
from app.api import api_router, API_V1_STR
from app.api.deps import create_access_token, decode_token
from app.db.session import get_db, init_db
from app.db.crud import crud_enterprise, crud_user
from app.schemas.enterprise import EnterpriseResponse
from sqlalchemy.orm import Session
import os
import logging

setup_logging()
logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.PROJECT_NAME,
    description=settings.DESCRIPTION,
    version=settings.VERSION,
    debug=settings.DEBUG,
    openapi_url=f"{API_V1_STR}/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(RequestLoggingMiddleware)

app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(StarletteHTTPException, http_exception_handler)

templates = Jinja2Templates(directory=settings.HTML_DIR)

app.mount("/static", StaticFiles(directory=settings.STATIC_DIR), name="static")

app.include_router(api_router, prefix=API_V1_STR)

@app.on_event("startup")
async def startup_event():
    logger.info("Starting CultureSenseAI application...")
    logger.info("Initializing database...")
    init_db()
    logger.info("Database initialization completed")
    logger.info(f"Application started successfully - {settings.PROJECT_NAME} v{settings.VERSION}")

@app.on_event("shutdown")
async def shutdown_event():
    logger.info("Shutting down CultureSenseAI application...")

@app.get("/login", response_class=HTMLResponse)
def login_page():
    html_path = os.path.join(settings.HTML_DIR, "login.html")
    with open(html_path, "r", encoding="utf-8") as f:
        html_content = f.read()
    return html_content

def get_login_error_html(error_message: str, title: str = "Login | CultureSense AI", heading: str = "Welcome to CultureSense AI", action: str = "/login"):
    html_path = os.path.join(settings.HTML_DIR, "login.html")
    with open(html_path, "r", encoding="utf-8") as f:
        html_content = f.read()
    html_content = html_content.replace("<title>Login | CultureSense AI</title>", f"<title>{title}</title>")
    html_content = html_content.replace(
        '<h1>Welcome to CultureSense AI</h1>',
        f'<h1>{heading}</h1>'
    )
    html_content = html_content.replace("action=\"/login\"", f"action=\"{action}\"")
    html_content = html_content.replace(
        '<div class="error-message" style="display: none;"></div>',
        f'<div class="error-message">{error_message}</div>'
    )
    return html_content

@app.post("/login")
async def login(request: Request, db: Session = Depends(get_db)):
    client_ip = request.client.host if request.client else "unknown"
    
    if login_rate_limiter.is_blocked(client_ip):
        remaining = login_rate_limiter.get_remaining_block_time(client_ip)
        return HTMLResponse(
            content=get_login_error_html(f"登录尝试次数过多，请 {remaining} 秒后再试"),
            status_code=status.HTTP_429_TOO_MANY_REQUESTS
        )
    
    form_data = await request.form()
    username = form_data.get("username")
    password = form_data.get("password")
    
    user = crud_user.authenticate(db, username, password)
    
    if not user:
        login_rate_limiter.record_attempt(
            client_ip, 
            max_requests=settings.LOGIN_RATE_LIMIT_REQUESTS,
            window_seconds=settings.LOGIN_RATE_LIMIT_WINDOW_SECONDS
        )
        return HTMLResponse(content=get_login_error_html("用户名或密码错误"))
    
    if user.status != "active":
        return HTMLResponse(content=get_login_error_html("用户已被禁用"))
    
    login_rate_limiter.clear_attempts(client_ip)
    crud_user.update_last_login(db, user.id)
    logger.info(f"User logged in: {username}")
    
    token_data = {
        "sub": user.username,
        "user_id": user.id,
        "enterprise_id": user.enterprise_id,
        "is_admin": user.is_admin,
        "is_platform_admin": user.is_platform_admin
    }
    access_token = create_access_token(token_data)
    
    response = RedirectResponse(url="/", status_code=status.HTTP_302_FOUND)
    response.set_cookie(
        key="access_token", 
        value=access_token, 
        httponly=True, 
        secure=not settings.DEBUG,
        samesite="lax",
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    )
    response.set_cookie(key="username", value=username, httponly=True, max_age=86400)
    
    return response

@app.get("/platform/login", response_class=HTMLResponse)
def platform_login_page():
    return HTMLResponse(content=get_login_error_html(
        "", 
        title="平台管理员登录 | CultureSense AI", 
        heading="平台管理员登录", 
        action="/platform/login"
    ).replace('<div class="error-message"></div>', '<div class="error-message" style="display: none;"></div>'))

@app.post("/platform/login")
async def platform_login(request: Request, db: Session = Depends(get_db)):
    client_ip = request.client.host if request.client else "unknown"
    
    if login_rate_limiter.is_blocked(client_ip):
        remaining = login_rate_limiter.get_remaining_block_time(client_ip)
        return HTMLResponse(
            content=get_login_error_html(
                f"登录尝试次数过多，请 {remaining} 秒后再试",
                title="平台管理员登录 | CultureSense AI",
                heading="平台管理员登录",
                action="/platform/login"
            ),
            status_code=status.HTTP_429_TOO_MANY_REQUESTS
        )
    
    form_data = await request.form()
    username = form_data.get("username")
    password = form_data.get("password")
    
    user = crud_user.authenticate(db, username, password)
    
    if not user or not user.is_platform_admin:
        login_rate_limiter.record_attempt(
            client_ip,
            max_requests=settings.LOGIN_RATE_LIMIT_REQUESTS,
            window_seconds=settings.LOGIN_RATE_LIMIT_WINDOW_SECONDS
        )
        return HTMLResponse(content=get_login_error_html(
            "用户名或密码错误，或非平台管理员",
            title="平台管理员登录 | CultureSense AI",
            heading="平台管理员登录",
            action="/platform/login"
        ))
    
    if user.status != "active":
        return HTMLResponse(content=get_login_error_html(
            "用户已被禁用",
            title="平台管理员登录 | CultureSense AI",
            heading="平台管理员登录",
            action="/platform/login"
        ))
    
    login_rate_limiter.clear_attempts(client_ip)
    crud_user.update_last_login(db, user.id)
    logger.info(f"Platform admin logged in: {username}")
    
    token_data = {
        "sub": user.username,
        "user_id": user.id,
        "enterprise_id": user.enterprise_id,
        "is_admin": user.is_admin,
        "is_platform_admin": user.is_platform_admin
    }
    access_token = create_access_token(token_data)
    
    response = RedirectResponse(url="/admin/dashboard", status_code=status.HTTP_302_FOUND)
    response.set_cookie(
        key="access_token", 
        value=access_token, 
        httponly=True, 
        secure=not settings.DEBUG,
        samesite="lax",
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    )
    response.set_cookie(key="username", value=username, httponly=True, max_age=86400)
    
    return response

@app.get("/", response_class=HTMLResponse)
def root(request: Request, db: Session = Depends(get_db)):
    access_token = request.cookies.get("access_token")
    if not access_token:
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
    
    token_data = decode_token(access_token)
    if not token_data:
        response = RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
        response.delete_cookie(key="access_token")
        response.delete_cookie(key="username")
        return response
    
    try:
        html_path = os.path.join(settings.HTML_DIR, "CultureSenseAI.html")
        with open(html_path, "r", encoding="utf-8") as f:
            html_content = f.read()
        
        script_tag = f'''<script>
            window.isAdmin = {str(token_data.is_admin).lower()};
            window.isPlatformAdmin = {str(token_data.is_platform_admin).lower()};
            window.enterpriseId = {token_data.enterprise_id or 0};
            window.userId = {token_data.user_id};
        </script>'''
        html_content = html_content.replace('</head>', script_tag + '</head>')
        
        return html_content
    except FileNotFoundError:
        logger.error("CultureSenseAI.html file not found")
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
                <p style="color: #999;">CultureSenseAI.html file not found.</p>
            </div>
        </body>
        </html>
        """

@app.get("/logout")
def logout():
    response = RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
    response.delete_cookie(key="access_token")
    response.delete_cookie(key="username")
    return response

@app.get("/platform/logout")
def platform_logout():
    response = RedirectResponse(url="/platform/login", status_code=status.HTTP_302_FOUND)
    response.delete_cookie(key="access_token")
    response.delete_cookie(key="username")
    return response

@app.get("/tickets", response_class=HTMLResponse)
def tickets_page(request: Request, db: Session = Depends(get_db)):
    access_token = request.cookies.get("access_token")
    if not access_token:
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
    
    token_data = decode_token(access_token)
    if not token_data:
        response = RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
        response.delete_cookie(key="access_token")
        response.delete_cookie(key="username")
        return response
    
    try:
        html_path = os.path.join(settings.HTML_DIR, "tickets.html")
        with open(html_path, "r", encoding="utf-8") as f:
            html_content = f.read()
        return html_content
    except FileNotFoundError:
        logger.error("tickets.html file not found")
        return """
        <!DOCTYPE html>
        <html lang="zh-CN">
        <head>
            <meta charset="UTF-8" />
            <meta name="viewport" content="width=device-width, initial-scale=1.0" />
            <title>工单服务 | CultureSense AI</title>
        </head>
        <body>
            <div style="text-align: center; padding: 100px;">
                <h1>工单服务</h1>
                <p>CultureSense AI 工单提交系统</p>
                <p style="color: #999;">tickets.html file not found.</p>
                <p><a href="/">返回首页</a></p>
            </div>
        </body>
        </html>
        """

@app.get("/expert/login", response_class=HTMLResponse)
def expert_login_page():
    html_path = os.path.join(settings.HTML_DIR, "expert-login.html")
    with open(html_path, "r", encoding="utf-8") as f:
        html_content = f.read()
    return html_content

def get_expert_login_error_html(error_message: str):
    html_path = os.path.join(settings.HTML_DIR, "expert-login.html")
    with open(html_path, "r", encoding="utf-8") as f:
        html_content = f.read()
    html_content = html_content.replace(
        '<div class="error-message" style="display: none;"></div>',
        f'<div class="error-message">{error_message}</div>'
    )
    return html_content

@app.post("/expert/login")
async def expert_login(request: Request, db: Session = Depends(get_db)):
    client_ip = request.client.host if request.client else "unknown"
    
    if login_rate_limiter.is_blocked(client_ip):
        remaining = login_rate_limiter.get_remaining_block_time(client_ip)
        return HTMLResponse(
            content=get_expert_login_error_html(f"登录尝试次数过多，请 {remaining} 秒后再试"),
            status_code=status.HTTP_429_TOO_MANY_REQUESTS
        )
    
    form_data = await request.form()
    username = form_data.get("username")
    password = form_data.get("password")
    
    user = crud_user.authenticate(db, username, password)
    
    if not user:
        login_rate_limiter.record_attempt(
            client_ip,
            max_requests=settings.LOGIN_RATE_LIMIT_REQUESTS,
            window_seconds=settings.LOGIN_RATE_LIMIT_WINDOW_SECONDS
        )
        return HTMLResponse(content=get_expert_login_error_html("用户名或密码错误"))
    
    if user.status != "active":
        return HTMLResponse(content=get_expert_login_error_html("用户已被禁用"))
    
    from app.db.crud import crud_expert
    expert_profile = crud_expert.get_by_user_id(db, user.id)
    if not expert_profile:
        return HTMLResponse(content=get_expert_login_error_html("该用户不是专家，请使用普通用户登录入口"))
    
    login_rate_limiter.clear_attempts(client_ip)
    crud_user.update_last_login(db, user.id)
    logger.info(f"Expert logged in: {username}")
    
    token_data = {
        "sub": user.username,
        "user_id": user.id,
        "enterprise_id": user.enterprise_id,
        "is_admin": user.is_admin,
        "is_platform_admin": user.is_platform_admin,
        "is_expert": True
    }
    access_token = create_access_token(token_data)
    
    response = RedirectResponse(url="/expert/service", status_code=status.HTTP_302_FOUND)
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=not settings.DEBUG,
        samesite="lax",
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    )
    response.set_cookie(key="username", value=username, httponly=True, max_age=86400)
    
    return response

@app.get("/expert/service", response_class=HTMLResponse)
def expert_service_page(request: Request, db: Session = Depends(get_db)):
    access_token = request.cookies.get("access_token")
    if not access_token:
        return RedirectResponse(url="/expert/login", status_code=status.HTTP_302_FOUND)
    
    token_data = decode_token(access_token)
    if not token_data:
        response = RedirectResponse(url="/expert/login", status_code=status.HTTP_302_FOUND)
        response.delete_cookie(key="access_token")
        response.delete_cookie(key="username")
        return response
    
    try:
        html_path = os.path.join(settings.HTML_DIR, "expert-service.html")
        with open(html_path, "r", encoding="utf-8") as f:
            html_content = f.read()
        return html_content
    except FileNotFoundError:
        logger.error("expert-service.html file not found")
        return """
        <!DOCTYPE html>
        <html lang="zh-CN">
        <head>
            <meta charset="UTF-8" />
            <meta name="viewport" content="width=device-width, initial-scale=1.0" />
            <title>专家服务中心 | CultureSense AI</title>
        </head>
        <body>
            <div style="text-align: center; padding: 100px;">
                <h1>专家服务中心</h1>
                <p>CultureSense AI 专家服务平台</p>
                <p style="color: #999;">expert-service.html file not found.</p>
                <p><a href="/expert/login">返回登录</a></p>
            </div>
        </body>
        </html>
        """

@app.get("/expert/logout")
def expert_logout():
    response = RedirectResponse(url="/expert/login", status_code=status.HTTP_302_FOUND)
    response.delete_cookie(key="access_token")
    response.delete_cookie(key="username")
    return response

@app.get("/live-support", response_class=HTMLResponse)
def live_support_page(request: Request, db: Session = Depends(get_db)):
    access_token = request.cookies.get("access_token")
    if not access_token:
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
    
    token_data = decode_token(access_token)
    if not token_data:
        response = RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
        response.delete_cookie(key="access_token")
        response.delete_cookie(key="username")
        return response
    
    try:
        html_path = os.path.join(settings.HTML_DIR, "live-support.html")
        with open(html_path, "r", encoding="utf-8") as f:
            html_content = f.read()
        return html_content
    except FileNotFoundError:
        logger.error("live-support.html file not found")
        return """
        <!DOCTYPE html>
        <html lang="zh-CN">
        <head>
            <meta charset="UTF-8" />
            <meta name="viewport" content="width=device-width, initial-scale=1.0" />
            <title>实时支持 | CultureSense AI</title>
        </head>
        <body>
            <div style="text-align: center; padding: 100px;">
                <h1>实时支持</h1>
                <p>CultureSense AI 实时在线客服系统</p>
                <p style="color: #999;">live-support.html file not found.</p>
                <p><a href="/">返回首页</a></p>
            </div>
        </body>
        </html>
        """

@app.get("/admin", response_class=HTMLResponse)
def admin_page(request: Request, db: Session = Depends(get_db)):
    access_token = request.cookies.get("access_token")
    if not access_token:
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
    
    token_data = decode_token(access_token)
    if not token_data or not token_data.is_admin:
        return RedirectResponse(url="/", status_code=status.HTTP_302_FOUND)
    
    try:
        html_path = os.path.join(settings.HTML_DIR, "admin.html")
        with open(html_path, "r", encoding="utf-8") as f:
            html_content = f.read()
        return html_content
    except FileNotFoundError:
        logger.error("admin.html file not found")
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
                <p style="color: #999;">admin.html file not found.</p>
            </div>
        </body>
        </html>
        """

@app.get("/admin/dashboard", response_class=HTMLResponse)
def admin_dashboard_page(request: Request, db: Session = Depends(get_db)):
    access_token = request.cookies.get("access_token")
    if not access_token:
        return RedirectResponse(url="/platform/login", status_code=status.HTTP_302_FOUND)
    
    token_data = decode_token(access_token)
    if not token_data or not token_data.is_platform_admin:
        return RedirectResponse(url="/", status_code=status.HTTP_302_FOUND)
    
    try:
        html_path = os.path.join(settings.HTML_DIR, "admin_dashboard.html")
        with open(html_path, "r", encoding="utf-8") as f:
            html_content = f.read()
        return html_content
    except FileNotFoundError:
        logger.error("admin_dashboard.html file not found")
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
                <p style="color: #999;">admin_dashboard.html file not found.</p>
                <p><a href="/platform/logout">退出登录</a></p>
            </div>
        </body>
        </html>
        """

@app.get("/api/enterprise", response_model=EnterpriseResponse)
def get_enterprise_info(
    enterprise_id: int = 1,
    db: Session = Depends(get_db)
):
    enterprise = crud_enterprise.get(db, enterprise_id)
    if not enterprise:
        raise HTTPException(status_code=404, detail="企业不存在")
    return EnterpriseResponse.model_validate(enterprise)

@app.get("/api/users")
def get_users_info(db: Session = Depends(get_db)):
    users = crud_user.get_multi(db, limit=100)
    return [
        {
            "id": u.id,
            "username": u.username,
            "email": u.email,
            "position": u.position,
            "is_admin": u.is_admin,
            "status": u.status,
            "created_at": u.created_at.isoformat() if u.created_at else None
        }
        for u in users
    ]

@app.get("/api/stats")
def get_stats_info(db: Session = Depends(get_db)):
    total_users = crud_user.get_count(db)
    active_users = crud_user.get_count(db, status="active")
    admin_count = crud_user.get_count(db, is_admin=True)
    
    enterprise_stats = crud_enterprise.get_stats(db)
    
    return {
        "totalUsers": total_users,
        "activeUsers": active_users,
        "adminCount": admin_count,
        "inactiveUsers": total_users - active_users,
        "totalEnterprises": enterprise_stats["total"],
        "activeEnterprises": enterprise_stats["active"]
    }

@app.get("/health")
def health_check():
    return {"status": "ok", "message": "CultureSenseAI API is running"}

@app.get("/api_test")
def api_test_page(request: Request, db: Session = Depends(get_db)):
    try:
        enterprise = crud_enterprise.get(db, 1)
        enterprise_data = EnterpriseResponse.model_validate(enterprise) if enterprise else {}
        
        users = crud_user.get_multi(db, limit=10)
        users_data = [
            {
                "id": u.id,
                "username": u.username,
                "email": u.email,
                "position": u.position,
                "is_admin": u.is_admin,
                "created_at": u.created_at.isoformat() if u.created_at else None
            }
            for u in users
        ]
        
        stats_data = get_stats_info(db)
        
        return templates.TemplateResponse("api_test.html", {
            "request": request,
            "enterprise_data": enterprise_data,
            "users_data": users_data,
            "stats_data": stats_data,
            "error": None
        })
    except Exception as e:
        logger.error(f"API test page error: {str(e)}")
        return templates.TemplateResponse("api_test.html", {
            "request": request,
            "enterprise_data": {},
            "users_data": [],
            "stats_data": {},
            "error": str(e)
        })
