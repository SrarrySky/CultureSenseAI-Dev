import pytest
from fastapi.testclient import TestClient


class TestUserAuthentication:
    def test_login_success(self, client, test_user):
        response = client.post(
            "/api/v1/users/login/json",
            json={"username": "testuser", "password": "testpassword123"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert "expires_in" in data

    def test_login_invalid_password(self, client, test_user):
        response = client.post(
            "/api/v1/users/login/json",
            json={"username": "testuser", "password": "wrongpassword"}
        )
        assert response.status_code == 401

    def test_login_invalid_username(self, client, test_user):
        response = client.post(
            "/api/v1/users/login/json",
            json={"username": "nonexistent", "password": "testpassword123"}
        )
        assert response.status_code == 401

    def test_get_current_user(self, client, auth_token):
        response = client.get(
            "/api/v1/users/me",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["username"] == "testuser"
        assert data["email"] == "test@example.com"

    def test_update_profile(self, client, auth_token):
        response = client.put(
            "/api/v1/users/me",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={
                "position": "Senior Developer",
                "phone": "13800138000"
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["position"] == "Senior Developer"
        assert data["phone"] == "13800138000"

    def test_change_password(self, client, auth_token):
        response = client.post(
            "/api/v1/users/me/change-password",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={
                "old_password": "testpassword123",
                "new_password": "newpassword123"
            }
        )
        assert response.status_code == 200

    def test_change_password_wrong_old(self, client, auth_token):
        response = client.post(
            "/api/v1/users/me/change-password",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={
                "old_password": "wrongpassword",
                "new_password": "newpassword123"
            }
        )
        assert response.status_code == 400


class TestEnterpriseEndpoints:
    def test_get_enterprises(self, client, auth_token):
        response = client.get(
            "/api/v1/enterprises/",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data
        assert "page" in data
        assert "page_size" in data

    def test_get_enterprise_by_id(self, client, auth_token, test_enterprise):
        response = client.get(
            f"/api/v1/enterprises/{test_enterprise.id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Test Enterprise"

    def test_create_enterprise_as_platform_admin(self, client, platform_admin_token):
        response = client.post(
            "/api/v1/enterprises/",
            headers={"Authorization": f"Bearer {platform_admin_token}"},
            json={
                "name": "New Enterprise",
                "industry": "Finance",
                "scale": "1-50",
                "status": "active"
            }
        )
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "New Enterprise"

    def test_create_enterprise_as_normal_user(self, client, auth_token):
        response = client.post(
            "/api/v1/enterprises/",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={
                "name": "New Enterprise",
                "industry": "Finance",
                "scale": "1-50"
            }
        )
        assert response.status_code == 403


class TestAdminEndpoints:
    def test_admin_users_list(self, client, platform_admin_token):
        response = client.get(
            "/api/v1/admin/users",
            headers={"Authorization": f"Bearer {platform_admin_token}"}
        )
        assert response.status_code == 200

    def test_admin_enterprises_list(self, client, platform_admin_token):
        response = client.get(
            "/api/v1/admin/enterprises",
            headers={"Authorization": f"Bearer {platform_admin_token}"}
        )
        assert response.status_code == 200

    def test_admin_access_denied_for_normal_user(self, client, auth_token):
        response = client.get(
            "/api/v1/admin/users",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 403
