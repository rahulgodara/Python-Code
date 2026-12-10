from werkzeug.security import check_password_hash
from repositories.user_repository import create_user, get_user_by_username
from services.user_service import register_user, login_user
from routes import auth_routes
import pytest
import sqlite3

# def create_user(client):
#     client.post(
#         "/users",
#         json={
#             "username": "rahul",
#             "email": "rahul@test.com",
#             "password": "123abcd"
#         }
#     )

def test_user_creation_success(client):
    user_id = add_user()
    assert user_id is not None

def add_user():
    return create_user(
        "rahul",
        "rahul@test.com",
        "hashed_password"
    )

def test_get_user_by_username(client):
    add_user()
    user = get_user_by_username("rahul")
    assert user["username"] == "rahul"
    assert user["email"] == "rahul@test.com"

def test_get_user_failure(client):
    user = get_user_by_username("nonuser")
    assert user is None

def test_create_user_duplicate_username(client):
    add_user()
    with pytest.raises(sqlite3.IntegrityError):
        create_user(
            "rahul",
            "another@test.com",
            "hashed_password"
        )

def test_create_user_duplicate_email(client):
    add_user()
    with pytest.raises(sqlite3.IntegrityError):
        create_user(
            "rahul2",
            "rahul@test.com",
            "hashed_password"
        )

# service layer tests
def test_register_valid_user(client):
    user_id = register_user("rahul", "rahul@test.com", "abcd123")
    assert user_id is not None

def test_register_user_duplicate_username(client):
    register_user("rahul", "rahul@test.com", "abcd123")

    with pytest.raises(ValueError, match="Username already exists"):
        register_user("rahul", "another@test.com", "abcd123")

def test_register_user_duplicate_email(client):
    user_id = register_user("rahul", "rahul@test.com", "abcd123")
    
    with pytest.raises(ValueError, match="Email id already exists"):
        user_id = register_user("rahul2", "rahul@test.com", "abcd123")
    assert user_id is not None

def test_register_user_hashed_password(client):
    user_id = register_user("rahul", "rahul@test.com", "abcd123")
    assert user_id is not None
    user = get_user_by_username("rahul")
    assert user["password_hash"] != "abcd123"

def test_register_user_check_hashed_password(client):
    user_id = register_user("rahul", "rahul@test.com", "abcd123")
    assert user_id is not None
    user = get_user_by_username("rahul")
    assert check_password_hash(
        user["password_hash"],
        "abcd123"
    )

def test_user_login_success(client):
    register_user("rahul", "rahul@test.com", "abcd123")
    user = login_user("rahul", "abcd123")
    assert user is not None
    assert user["username"]=="rahul"
    assert user["email"]=="rahul@test.com"

def test_user_login_failure(client):
    register_user("rahul", "rahul@test.com", "abcd123")
    with pytest.raises(ValueError, match="Invalid username or password"):  
        login_user("rahul", "xyz123")

def test_user_login_username_error(client):
    register_user("rahul", "rahul@test.com", "abcd123")
    with pytest.raises(ValueError, match="Invalid username or password"):
        login_user("rahul2", "abcd123")
    
def test_user_login_returns_no_password(client):
    register_user("rahul", "rahul@test.com", "abcd123")
    response = login_user("rahul", "abcd123")
    assert "password" not in response
    assert "password_hash" not in response


#Routes layer tests
def add_dummy_user():
    return register_user(
            "rahul",
            "rahul@test.com",
            "hashed_password"
        )
def test_login_success(client):
    add_dummy_user()
    response = client.post(
        "/auth/login",
        json = {
            "username": "rahul",
            "password": "hashed_password"
        }
    )
    assert response.status_code == 200

def test_login_failure(client):
    add_dummy_user()
    response = client.post(
        "/auth/login",
        json = {
            "username": "rahul",
            "password": "different_password"
        }
    )
    assert response.status_code == 401

def test_login_unknown_username(client):
    add_dummy_user()
    response = client.post(
        "/auth/login",
        json = {
            "username": "rahul2",
            "password": "hashed_password"
        }
    )
    assert response.status_code == 401
    assert response.json["error"] == "Invalid username or password"

def test_login_without_username(client):
    add_dummy_user()
    response = client.post(
        "/auth/login",
        json = {
            "password": "hashed_password"
        }
    )
    assert response.status_code == 400
    assert response.json["error"] == "Username and password are required"

def test_login_without_password(client):
    add_dummy_user()
    response = client.post(
        "/auth/login",
        json = {
            "username": "rahul2"
        }
    )
    assert response.status_code == 400
    assert response.json["error"] == "Username and password are required"

def test_login_success_contains_token(client):
    add_dummy_user()
    response = client.post(
        "/auth/login",
        json = {
            "username": "rahul",
            "password": "hashed_password"
        }
    )
    assert response.status_code == 200
    assert "access_token" in response.json
    assert response.json["access_token"] is not None

def test_login_empty_request_body(client):
    response = client.post("/auth/login", json={})

    assert response.status_code == 400

