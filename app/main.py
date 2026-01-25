from fastapi import FastAPI
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
import os

app = FastAPI(title="CultureSenseAI")

# 挂载静态文件目录
app.mount("/static", StaticFiles(directory=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static")), name="static")

@app.get("/", response_class=HTMLResponse)
def root():
    # 读取HTML文件
    html_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pages", "CultureSenseAI.html")
    with open(html_path, "r", encoding="utf-8") as f:
        html_content = f.read()
    return html_content