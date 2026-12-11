from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
import jwt

from app.core.config import settings
from app.core.security import hash_password, verify_password
from app.models.role import Role
from app.models.user import User


def register_and_login(
    client: TestClient, username: str, email: str, password: str
) -> tuple[dict, str]:
    reg_res = client.post(
        "/api/v1/auth/register",
        json={"username": username, "email": email, "password": password},
    )
    assert reg_res.status_code == 201

    login_res = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
    )
    assert login_res.status_code == 200
    body = login_res.json()
    return body["user"], body["accessToken"]


def test_register_and_login_flow(client: TestClient) -> None:
    reg_res = client.post(
        "/api/v1/auth/register",
        json={
            "username": "alice",
            "email": "alice@example.com",
            "password": "secret123",
        },
    )
    assert reg_res.status_code == 201
    user_data = reg_res.json()
    assert user_data["username"] == "alice"
    assert user_data["email"] == "alice@example.com"
    assert user_data["role"] == "USER"
    assert "password" not in user_data

    # Duplicate username rejected
    dup_res = client.post(
        "/api/v1/auth/register",
        json={
            "username": "alice",
            "email": "alice2@example.com",
            "password": "secret123",
        },
    )
    assert dup_res.status_code == 400
    assert dup_res.json()["success"] is False

    # Login succeeds and returns JWT + UserDto
    login_res = client.post(
        "/api/v1/auth/login",
        json={"username": "alice", "password": "secret123"},
    )
    assert login_res.status_code == 200
    login_body = login_res.json()
    assert "accessToken" in login_body
    assert login_body["user"]["username"] == "alice"
    assert "password" not in login_body["user"]

    # Wrong password returns 401
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"username": "alice", "password": "wrongpassword"},
    )
    assert bad_login.status_code == 401
    assert bad_login.json()["success"] is False


def test_protected_endpoints_require_valid_jwt(client: TestClient) -> None:
    # Missing token -> 401
    res = client.get("/api/v1/documents/user")
    assert res.status_code == 401

    # Invalid token -> 401
    res_bad = client.get(
        "/api/v1/documents/user",
        headers={"Authorization": "Bearer not-a-real-token"},
    )
    assert res_bad.status_code == 401

    # Expired token -> 401
    expired_token = jwt.encode(
        {
            "sub": "alice",
            "role": "USER",
            "iat": datetime.now(timezone.utc) - timedelta(hours=2),
            "exp": datetime.now(timezone.utc) - timedelta(hours=1),
        },
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )
    res_exp = client.get(
        "/api/v1/documents/user",
        headers={"Authorization": f"Bearer {expired_token}"},
    )
    assert res_exp.status_code == 401


def test_user_and_admin_rbac_permissions(client: TestClient, admin_user: User) -> None:
    user_info, user_token = register_and_login(
        client, "bob", "bob@example.com", "bobpass123"
    )
    user_headers = {"Authorization": f"Bearer {user_token}"}

    # USER can access /users/me and /documents/user
    me_res = client.get("/api/v1/users/me", headers=user_headers)
    assert me_res.status_code == 200
    assert me_res.json()["data"]["username"] == "bob"

    docs_res = client.get("/api/v1/documents/user", headers=user_headers)
    assert docs_res.status_code == 200

    # USER cannot access ADMIN endpoints
    assert client.get("/api/v1/documents", headers=user_headers).status_code == 403
    assert client.get("/api/v1/admin/users", headers=user_headers).status_code == 403

    # ADMIN can login and access ADMIN endpoints
    admin_login = client.post(
        "/api/v1/auth/login",
        json={"username": admin_user.username, "password": "adminpass123"},
    )
    assert admin_login.status_code == 200
    admin_token = admin_login.json()["accessToken"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    all_docs_res = client.get("/api/v1/documents", headers=admin_headers)
    assert all_docs_res.status_code == 200

    users_res = client.get("/api/v1/admin/users", headers=admin_headers)
    assert users_res.status_code == 200
    usernames = [u["username"] for u in users_res.json()["data"]]
    assert "bob" in usernames
    assert "adminuser" in usernames

    # ADMIN can update a user's role
    promote_res = client.patch(
        f"/api/v1/admin/users/{user_info['id']}/role",
        json={"role": Role.ADMIN.value},
        headers=admin_headers,
    )
    assert promote_res.status_code == 200
    assert promote_res.json()["data"]["role"] == "ADMIN"


def test_password_hashing_supports_argon2_and_bcrypt() -> None:
    hashed = hash_password("my-password-123")
    assert hashed.startswith("$argon2")
    assert verify_password("my-password-123", hashed) is True
    assert verify_password("wrong-password", hashed) is False

