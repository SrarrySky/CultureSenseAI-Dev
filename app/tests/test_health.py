from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


class TestHealthEndpoints:
    def test_health_check(self):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] in ["ok", "degraded"]
        assert "timestamp" in data
        assert "checks" in data
        assert "database" in data["checks"]

    def test_api_health_check(self):
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] in ["ok", "degraded"]

    def test_health_ready(self):
        response = client.get("/api/v1/health/ready")
        assert response.status_code in [200, 503]

    def test_health_live(self):
        response = client.get("/api/v1/health/live")
        assert response.status_code == 200
        assert response.json() == {"status": "alive"}


class TestRootEndpoint:
    def test_root_endpoint(self):
        response = client.get("/")
        assert response.status_code == 200
        assert "<!DOCTYPE html" in response.text


class TestAuthentication:
    def test_login_without_credentials(self):
        response = client.post("/api/v1/users/login", data={})
        assert response.status_code == 422

    def test_login_with_invalid_credentials(self):
        response = client.post(
            "/api/v1/users/login",
            data={"username": "invalid", "password": "invalid"}
        )
        assert response.status_code == 401

    def test_login_json_without_credentials(self):
        response = client.post("/api/v1/users/login/json", json={})
        assert response.status_code == 422

    def test_login_json_with_invalid_credentials(self):
        response = client.post(
            "/api/v1/users/login/json",
            json={"username": "invalid", "password": "invalid"}
        )
        assert response.status_code == 401

    def test_me_without_token(self):
        response = client.get("/api/v1/users/me")
        assert response.status_code == 401


class TestEnterprises:
    def test_get_enterprises_without_auth(self):
        response = client.get("/api/v1/enterprises/")
        assert response.status_code == 401

    def test_get_enterprise_without_auth(self):
        response = client.get("/api/v1/enterprises/1")
        assert response.status_code == 401

    def test_create_enterprise_without_auth(self):
        response = client.post(
            "/api/v1/enterprises/",
            json={
                "name": "Test Company",
                "industry": "Tech",
                "scale": "51-200"
            }
        )
        assert response.status_code == 401


class TestAdminEndpoints:
    def test_admin_users_without_auth(self):
        response = client.get("/api/v1/admin/users")
        assert response.status_code == 401

    def test_admin_enterprises_without_auth(self):
        response = client.get("/api/v1/admin/enterprises")
        assert response.status_code == 401
