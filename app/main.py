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
    http_exception_handler
)
from app.api import api_router, API_V1_STR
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

@app.post("/login")
async def login(request: Request, db: Session = Depends(get_db)):
    form_data = await request.form()
    username = form_data.get("username")
    password = form_data.get("password")
    
    user = crud_user.authenticate(db, username, password)
    
    if not user:
        html_path = os.path.join(settings.HTML_DIR, "login.html")
        with open(html_path, "r", encoding="utf-8") as f:
            html_content = f.read()
        html_content = html_content.replace(
            '<div class="error-message" style="display: none;"></div>',
            '<div class="error-message">用户名或密码错误</div>'
        )
        return HTMLResponse(content=html_content)
    
    if user.status != "active":
        html_path = os.path.join(settings.HTML_DIR, "login.html")
        with open(html_path, "r", encoding="utf-8") as f:
            html_content = f.read()
        html_content = html_content.replace(
            '<div class="error-message" style="display: none;"></div>',
            '<div class="error-message">用户已被禁用</div>'
        )
        return HTMLResponse(content=html_content)
    
    crud_user.update_last_login(db, user.id)
    logger.info(f"User logged in: {username}")
    
    response = RedirectResponse(url="/", status_code=status.HTTP_302_FOUND)
    response.set_cookie(key="username", value=username, httponly=True, max_age=86400)
    response.set_cookie(key="is_admin", value=str(user.is_admin).lower(), httponly=False, max_age=86400)
    response.set_cookie(key="is_platform_admin", value=str(user.is_platform_admin).lower(), httponly=False, max_age=86400)
    response.set_cookie(key="enterprise_id", value=str(user.enterprise_id or 0), httponly=False, max_age=86400)
    
    return response

@app.get("/platform/login", response_class=HTMLResponse)
def platform_login_page():
    html_path = os.path.join(settings.HTML_DIR, "login.html")
    with open(html_path, "r", encoding="utf-8") as f:
        html_content = f.read()
    html_content = html_content.replace("<title>Login | CultureSense AI</title>", "<title>平台管理员登录 | CultureSense AI</title>")
    html_content = html_content.replace(
        '<h1>Welcome to CultureSense AI</h1>',
        '<h1>平台管理员登录</h1>'
    )
    html_content = html_content.replace("action=\"/login\"", "action=\"/platform/login\"")
    return html_content

@app.post("/platform/login")
async def platform_login(request: Request, db: Session = Depends(get_db)):
    form_data = await request.form()
    username = form_data.get("username")
    password = form_data.get("password")
    
    user = crud_user.authenticate(db, username, password)
    
    if not user or not user.is_platform_admin:
        html_path = os.path.join(settings.HTML_DIR, "login.html")
        with open(html_path, "r", encoding="utf-8") as f:
            html_content = f.read()
        html_content = html_content.replace("<title>Login | CultureSense AI</title>", "<title>平台管理员登录 | CultureSense AI</title>")
        html_content = html_content.replace(
            '<h1>Welcome to CultureSense AI</h1>',
            '<h1>平台管理员登录</h1>'
        )
        html_content = html_content.replace("action=\"/login\"", "action=\"/platform/login\"")
        html_content = html_content.replace(
            '<div class="error-message" style="display: none;"></div>',
            '<div class="error-message">用户名或密码错误，或非平台管理员</div>'
        )
        return HTMLResponse(content=html_content)
    
    if user.status != "active":
        html_path = os.path.join(settings.HTML_DIR, "login.html")
        with open(html_path, "r", encoding="utf-8") as f:
            html_content = f.read()
        html_content = html_content.replace("<title>Login | CultureSense AI</title>", "<title>平台管理员登录 | CultureSense AI</title>")
        html_content = html_content.replace(
            '<h1>Welcome to CultureSense AI</h1>',
            '<h1>平台管理员登录</h1>'
        )
        html_content = html_content.replace("action=\"/login\"", "action=\"/platform/login\"")
        html_content = html_content.replace(
            '<div class="error-message" style="display: none;"></div>',
            '<div class="error-message">用户已被禁用</div>'
        )
        return HTMLResponse(content=html_content)
    
    crud_user.update_last_login(db, user.id)
    logger.info(f"Platform admin logged in: {username}")
    
    response = RedirectResponse(url="/admin/dashboard", status_code=status.HTTP_302_FOUND)
    response.set_cookie(key="username", value=username, httponly=True, max_age=86400)
    response.set_cookie(key="is_admin", value=str(user.is_admin).lower(), httponly=False, max_age=86400)
    response.set_cookie(key="is_platform_admin", value=str(user.is_platform_admin).lower(), httponly=False, max_age=86400)
    response.set_cookie(key="enterprise_id", value=str(user.enterprise_id or 0), httponly=False, max_age=86400)
    
    return response

@app.get("/", response_class=HTMLResponse)
def root(request: Request):
    username = request.cookies.get("username")
    if not username:
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
    
    try:
        html_path = os.path.join(settings.HTML_DIR, "CultureSenseAI.html")
        with open(html_path, "r", encoding="utf-8") as f:
            html_content = f.read()
        
        is_admin = request.cookies.get("is_admin", "false")
        is_platform_admin = request.cookies.get("is_platform_admin", "false")
        enterprise_id = request.cookies.get("enterprise_id", "0")
        
        script_tag = f'''<script>
            window.isAdmin = {is_admin};
            window.isPlatformAdmin = {is_platform_admin};
            window.enterpriseId = {enterprise_id};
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
    response.delete_cookie(key="username")
    response.delete_cookie(key="is_admin")
    response.delete_cookie(key="is_platform_admin")
    response.delete_cookie(key="enterprise_id")
    return response

@app.get("/platform/logout")
def platform_logout():
    response = RedirectResponse(url="/platform/login", status_code=status.HTTP_302_FOUND)
    response.delete_cookie(key="username")
    response.delete_cookie(key="is_admin")
    response.delete_cookie(key="is_platform_admin")
    response.delete_cookie(key="enterprise_id")
    return response

@app.get("/admin", response_class=HTMLResponse)
def admin_page(request: Request):
    username = request.cookies.get("username")
    if not username:
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
    
    is_admin = request.cookies.get("is_admin")
    if is_admin != "true":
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
def admin_dashboard_page(request: Request):
    username = request.cookies.get("username")
    if not username:
        return RedirectResponse(url="/platform/login", status_code=status.HTTP_302_FOUND)
    
    is_platform_admin = request.cookies.get("is_platform_admin")
    if is_platform_admin != "true":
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
