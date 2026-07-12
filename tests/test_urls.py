import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.database import get_db, Base

TEST_DB_URL = "postgresql://postgres:arvind123@localhost:5432/url_shortener_test"

@pytest.fixture(scope="function")
def test_db():
    engine = create_engine(TEST_DB_URL)
    Base.metadata.create_all(bind=engine)
    TestSession = sessionmaker(bind=engine)
    db = TestSession()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)

@pytest.fixture(scope="function")
def client(test_db):
    def override_get_db():
        try:
            yield test_db
        finally:
            pass
    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()

@pytest.fixture
def auth_token(client):
    client.post("/users/register", json={
        "email": "test@gmail.com",
        "password": "Secret123"
    })
    response = client.post("/users/login", data={
        "username": "test@gmail.com",
        "password": "Secret123"
    })
    return response.json()["access_token"]

def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_register(client):
    response = client.post("/users/register", json={
        "email": "test@gmail.com",
        "password": "Secret123"
    })
    assert response.status_code == 200
    assert response.json()["email"] == "test@gmail.com"

def test_login(client):
    client.post("/users/register", json={
        "email": "test@gmail.com",
        "password": "Secret123"
    })
    response = client.post("/users/login", data={
        "username": "test@gmail.com",
        "password": "Secret123"
    })
    assert response.status_code == 200
    assert "access_token" in response.json()

def test_shorten_url(client, auth_token):
    response = client.post(
        "/shorten",
        json={"original_url": "https://google.com"},
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    assert response.status_code == 200
    assert "short_code" in response.json()
    assert "short_url" in response.json()

def test_shorten_url_unauthorized(client):
    response = client.post(
        "/shorten",
        json={"original_url": "https://google.com"}
    )
    assert response.status_code == 401

def test_redirect(client, auth_token):
    # Create short URL
    response = client.post(
        "/shorten",
        json={"original_url": "https://google.com"},
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    short_code = response.json()["short_code"]

    # Test redirect
    response = client.get(f"/{short_code}", follow_redirects=False)
    assert response.status_code == 302
    assert response.headers["location"] == "https://google.com"

def test_get_my_urls(client, auth_token):
    # Create 2 URLs
    client.post(
        "/shorten",
        json={"original_url": "https://google.com"},
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    client.post(
        "/shorten",
        json={"original_url": "https://github.com"},
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    response = client.get(
        "/my/urls",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    assert response.status_code == 200
    assert len(response.json()) == 2

def test_delete_url(client, auth_token):
    response = client.post(
        "/shorten",
        json={"original_url": "https://google.com"},
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    short_code = response.json()["short_code"]

    response = client.delete(
        f"/{short_code}",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    assert response.status_code == 200
    assert response.json()["message"] == "URL deleted successfully"