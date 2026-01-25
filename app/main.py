from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.logging import setup_logging
from app.api import api_router, API_V1_STR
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

@app.get("/", response_class=HTMLResponse)
def root():
    """根路径，返回CultureSenseAI.html页面"""
    try:
        html_path = os.path.join(settings.HTML_DIR, "CultureSenseAI.html")
        with open(html_path, "r", encoding="utf-8") as f:
            html_content = f.read()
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
                <p style="color: #999;">CultureSenseAI.html file not found. Please make sure the file exists in the InitCultureSenseAIPage directory.</p>
            </div>
        </body>
        </html>
        """

@app.get("/health")
def health_check():
    """健康检查端点"""
    return {"status": "ok", "message": "CultureSenseAI API is running"}
