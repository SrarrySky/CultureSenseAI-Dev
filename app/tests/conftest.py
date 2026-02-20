import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.db.session import Base
from app.db.models import User, Enterprise
from app.api.deps import get_db
from app.db.crud import get_password_hash

SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(scope="function")
def db_session():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client():
    return TestClient(app)


@pytest.fixture(scope="function")
def test_enterprise(db_session):
    enterprise = Enterprise(
        name="Test Enterprise",
        industry="Technology",
        scale="51-200",
        status="active"
    )
    db_session.add(enterprise)
    db_session.commit()
    db_session.refresh(enterprise)
    return enterprise


@pytest.fixture(scope="function")
def test_user(db_session, test_enterprise):
    user = User(
        username="testuser",
        email="test@example.com",
        password_hash=get_password_hash("testpassword123"),
        enterprise_id=test_enterprise.id,
        is_admin=False,
        is_platform_admin=False,
        position="Developer",
        status="active"
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture(scope="function")
def test_admin_user(db_session, test_enterprise):
    user = User(
        username="adminuser",
        email="admin@example.com",
        password_hash=get_password_hash("adminpassword123"),
        enterprise_id=test_enterprise.id,
        is_admin=True,
        is_platform_admin=False,
        position="Manager",
        status="active"
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture(scope="function")
def test_platform_admin(db_session):
    user = User(
        username="platformadmin",
        email="platform@example.com",
        password_hash=get_password_hash("platformpassword123"),
        enterprise_id=None,
        is_admin=False,
        is_platform_admin=True,
        position="Admin",
        status="active"
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture(scope="function")
def auth_token(client, test_user):
    response = client.post(
        "/api/v1/users/login/json",
        json={"username": "testuser", "password": "testpassword123"}
    )
    return response.json()["access_token"]


@pytest.fixture(scope="function")
def admin_token(client, test_admin_user):
    response = client.post(
        "/api/v1/users/login/json",
        json={"username": "adminuser", "password": "adminpassword123"}
    )
    return response.json()["access_token"]


@pytest.fixture(scope="function")
def platform_admin_token(client, test_platform_admin):
    response = client.post(
        "/api/v1/users/login/json",
        json={"username": "platformadmin", "password": "platformpassword123"}
    )
    return response.json()["access_token"]
