from fastapi.testclient import TestClient
from app.main import app

# 创建测试客户端
client = TestClient(app)

def test_health_check():
    """测试健康检查端点"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "message": "CultureSenseAI API is running"}

def test_api_health_check():
    """测试API健康检查端点"""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "message": "CultureSenseAI API is running"}

def test_root_endpoint():
    """测试根路径端点"""
    response = client.get("/")
    assert response.status_code == 200
    assert "<!DOCTYPE html" in response.text
    assert "CultureSense AI | Enterprise Console" in response.text
