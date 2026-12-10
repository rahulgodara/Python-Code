import pytest
from tm7_app import create_app
import sqlite3
from services.user_service import register_user

@pytest.fixture
def client(tmp_path):
    test_db = tmp_path / "test_task.db"
    connection = sqlite3.connect(test_db)
    
    connection.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            status TEXT NOT NULL,
            user_id INTEGER NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );
    """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS task_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id INTEGER NOT NULL,
            old_status TEXT NOT NULL,
            new_status TEXT NOT NULL,
            FOREIGN KEY (task_id) REFERENCES tasks(id) on delete cascade
        )
    """)

    connection.execute("""
        INSERT INTO tasks (title, status, user_id)
        VALUES (?, ?, ?)
    """, ("Learn FastAPI properly", "completed", 1))

    connection.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    connection.commit()
    connection.close()


    app = create_app()
    app.config["TESTING"] = True
    app.config["DATABASE"] = str(test_db)
    with app.app_context():
        yield app.test_client()

    # Teardown
    print("Test finished")
    # return app.test_client()

@pytest.fixture
def test_user():
    return register_user(
        "testuser",
        "testuser@test.com",
        "password123"
    )


@pytest.fixture
def auth_headers(client, test_user):
    response = client.post(
        "/auth/login",
        json={
            "username": "testuser",
            "password": "password123"
        }
    )

    token = response.json["access_token"]

    return {
        "Authorization": f"Bearer {token}"
    }

@pytest.fixture
def user_id(test_user):
    return test_user
