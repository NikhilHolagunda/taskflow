"""Integration tests for the TaskFlow API. They need a real PostgreSQL (see DATABASE_URL)."""

import uuid

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def register(client, email=None, password="secret123"):
    email = email or f"user-{uuid.uuid4().hex[:8]}@example.com"
    response = client.post("/auth/register", json={"email": email, "password": password})
    assert response.status_code == 201, response.text
    return email, {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_register_login_and_me(client):
    email, headers = register(client)

    assert client.post("/auth/register", json={"email": email, "password": "secret123"}).status_code == 409
    assert client.post("/auth/login", json={"email": email, "password": "wrong-pass"}).status_code == 401
    login = client.post("/auth/login", json={"email": email, "password": "secret123"})
    assert login.status_code == 200
    assert client.get("/auth/me", headers=headers).json()["email"] == email


def test_tasks_need_a_token(client):
    assert client.get("/tasks").status_code == 401


def test_task_crud(client):
    _, headers = register(client)

    created = client.post("/tasks", json={"title": "Write tests", "priority": "high"}, headers=headers)
    assert created.status_code == 201
    task_id = created.json()["id"]

    moved = client.patch(f"/tasks/{task_id}", json={"status": "doing"}, headers=headers)
    assert moved.json()["status"] == "doing"

    assert [t["id"] for t in client.get("/tasks", headers=headers).json()] == [task_id]
    assert client.delete(f"/tasks/{task_id}", headers=headers).status_code == 204
    assert client.get("/tasks", headers=headers).json() == []


def test_users_only_see_their_own_tasks(client):
    _, alice = register(client)
    _, bob = register(client)
    task_id = client.post("/tasks", json={"title": "Alice only"}, headers=alice).json()["id"]

    assert client.get("/tasks", headers=bob).json() == []
    assert client.patch(f"/tasks/{task_id}", json={"title": "x"}, headers=bob).status_code == 404
    assert client.delete(f"/tasks/{task_id}", headers=bob).status_code == 404
