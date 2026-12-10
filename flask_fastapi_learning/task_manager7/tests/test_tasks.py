import pytest
import routes.task_routes as task_routes
from unittest.mock import patch
from repositories.task_repository import get_task_history_repo, row_to_task, update_task_by_id, create_task, get_all_tasks
from tm_database import get_db_connection
import sqlite3

def test_get_tasks(client, auth_headers):
    response = client.get("/tasks",
        headers = auth_headers
    )

    assert response.status_code == 200

def test_get_task_success(client, auth_headers):
    response = client.get("/tasks/1",
        headers = auth_headers)
    print(response.json)
    assert response.status_code == 200
    assert response.json["task"]["id"] == 1
    assert response.json["task"]["status"] == 'completed'
    assert response.json["task"]["title"] == 'Learn FastAPI properly'

@pytest.mark.parametrize("task_id", [0, 999, 10000])
def test_get_task_failure(client, task_id, auth_headers):
    response = client.get(f"/tasks/{task_id}",
        headers = auth_headers)
    assert response.status_code == 404

def test_create_task_success(client, auth_headers):
    response = client.post(
        "/tasks",
        json={"title": "Learn pytest"},
        headers = auth_headers
    )

    print(response.json)

    assert response.status_code == 201
    assert response.json["message"] == "Task created successfully"
    assert response.json["task"]["title"] == "Learn pytest"

def test_create_task_missing_title(client, auth_headers):
    response = client.post(
        "/tasks",
        json={},
        headers = auth_headers
    )

    print(response.json)

    assert response.status_code == 400
    assert response.json["error"] == "Title is invalid"

def test_create_task_empty_title(client, auth_headers):
    response = client.post(
        "/tasks",
        json={"title": ""},
        headers = auth_headers
    )

    assert response.status_code == 400
    assert response.json["error"] == "Title is invalid"

def test_create_task_whitespace_title(client, auth_headers):
    response = client.post(
        "/tasks",
        json={"title": "     "},
        headers = auth_headers
    )

    assert response.status_code == 400
    assert response.json["error"] == "Title is invalid"


def test_create_task_invalid_json(client, auth_headers):
    response = client.post(
        "/tasks",
        data = "This is not json",
        content_type = "application/json",
        headers = auth_headers
    )

    assert response.status_code==400
    assert response.json['error']== 'Invalid JSON'

def test_create_task_json_array(client, auth_headers):
    response = client.post(
        "/tasks",
        json=["Learn pytest", "Learn Flask"],
        headers = auth_headers
    )

    assert response.status_code==400
    assert response.json['error']== 'Invalid JSON'

def test_create_task_unsupported_field(client, auth_headers):
    response = client.post(
        "/tasks",
        json={"title": "a new task", "priority":"high"},
        headers = auth_headers
    )
    print(response.json)
    assert response.status_code==400
    assert response.json['error']== 'Unsupported fields'

def test_create_task_title_number(client, auth_headers):
    response = client.post(
        "/tasks",
        json={"title": 123},
        headers = auth_headers
    )
    print(response.json)
    assert response.status_code==400
    assert response.json['error']== 'Title is invalid'

def test_create_task_title_boolean(client, auth_headers):
    response = client.post(
        "/tasks",
        json={"title": True},
        headers = auth_headers
    )
    print(response.json)
    assert response.status_code==400
    assert response.json['error']== 'Title is invalid'

def test_create_task_title_null(client, auth_headers):
    response = client.post(
        "/tasks",
        json={"title": None},
        headers = auth_headers
    )
    print(response.json)
    assert response.status_code==400
    assert response.json['error']== 'Title is invalid'

def test_create_task_database_error(client, auth_headers):
    with patch(
        "routes.task_routes.create_task_service",
        side_effect=sqlite3.Error("Database error")
    ):
        response = client.post(
            "/tasks",
            json = {"title":"New task"},
        headers = auth_headers
        )
    print(response.json)
    assert response.status_code==500
    assert response.json['error']== "Unable to create task due to a database error"

def test_update_task_with_title(client, auth_headers, user_id):
    old_history = get_task_history_repo(1, user_id)
    print(f"old history -->{old_history}")
    response = client.patch(
        "/tasks/1",
        json={"title": "Learn complete pytest"},
        headers = auth_headers
    )

    print(response.json)
    new_history = get_task_history_repo(1, user_id)
    print(f"new history -->{new_history}")
    assert response.status_code == 200
    assert response.json["message"] == "Task updated successfully"
    assert response.json["task"]["title"] == "Learn complete pytest"
    assert old_history["history"] == new_history["history"]

def test_update_task_status_creates_history(client, auth_headers, user_id):
    response = client.post(
        "/tasks",
        json = {"title":"This is a new task"},
        headers = auth_headers
    )
    print(response.json)
    assert response.status_code==201
    task_id = response.json["task"]["id"]
    print(f"id -------------{task_id}")
    old_history = get_task_history_repo(task_id, user_id)
    print(f"old history -->{old_history}")
    response = client.patch(
        f"/tasks/{task_id}",
        json={"status": "in_progress"},
        headers = auth_headers
    )
    print(response.json)
    new_history = get_task_history_repo(task_id, user_id)
    print(f"new history -->{new_history}")
    assert response.status_code == 200
    assert response.json["message"] == "Task updated successfully"
    assert response.json["task"]["title"] == "This is a new task"

    # assert old_history["history"][0]["old_status"] == "None"
    # assert old_history["history"][0]["new_status"] == "pending"
    # assert new_history["history"][1]["old_status"] == "pending"
    # assert new_history["history"][1]["new_status"] == "in_progress"

    # Verify a new history record was added
    assert len(new_history["history"]) == len(old_history["history"]) + 1

    # Verify the latest history record
    latest_history = new_history["history"][-1]

    assert latest_history["old_status"] == "pending"
    assert latest_history["new_status"] == "in_progress"

def test_completed_task_cannot_be_changed_to_pending(client, auth_headers, user_id):
    response = client.post(
        "/tasks",
        json = {"title":"A brand new task"},
        headers = auth_headers
    )
    print(response.json)
    assert response.status_code==201
    
    task_id = response.json["task"]["id"]
    print(f"id -------------{task_id}")
    
    old_history = get_task_history_repo(task_id, user_id)
    print(f"old history -->{old_history}")
    
    response = client.patch(
        f"/tasks/{task_id}",
        json={"status": "completed"},
        headers = auth_headers
    )

    assert response.status_code==200
    
    completed_history = get_task_history_repo(task_id, user_id)
    assert len(completed_history["history"]) == len(old_history["history"]) + 1
    latest_history = completed_history["history"][-1]

    assert latest_history["old_status"] == "pending"
    assert latest_history["new_status"] == "completed"

    response = client.patch(
        f"/tasks/{task_id}",
        json={"status": "pending"},
        headers = auth_headers
    )
    print("latest response ----->",response.json)
    new_history = get_task_history_repo(task_id, user_id)

    assert response.status_code == 400
    assert response.json["error"] == "Completed task cannot move back backwards"
    latest_history = new_history["history"][-1]
    
    assert latest_history["old_status"] == "pending"
    assert latest_history["new_status"] == "completed"
    assert new_history["status"]=="completed"
    assert new_history["history"]==completed_history["history"]

def test_in_progress_task_cannot_be_changed_to_pending(client, auth_headers, user_id):
    response = client.post(
        "/tasks",
        json = {"title":"A brand new task"},
        headers = auth_headers
    )
    assert response.status_code==201
    
    task_id = response.json["task"]["id"]
    old_history = get_task_history_repo(task_id, user_id)
    
    response = client.patch(
        f"/tasks/{task_id}",
        json={"status": "in_progress"},
        headers = auth_headers
    )

    assert response.status_code==200
    
    in_progress_history = get_task_history_repo(task_id, user_id)
    assert len(in_progress_history["history"]) == len(old_history["history"]) + 1
    
    latest_history = in_progress_history["history"][-1]

    assert latest_history["old_status"] == "pending"
    assert latest_history["new_status"] == "in_progress"

    response = client.patch(
        f"/tasks/{task_id}",
        json={"status": "pending"},
        headers = auth_headers
    )
    
    new_history = get_task_history_repo(task_id, user_id)

    assert response.status_code == 400
    assert response.json["error"] == "In_progress task cannot move back to pending"
    latest_history = new_history["history"][-1]
    
    assert new_history["status"]=="in_progress"
    assert new_history["history"]==in_progress_history["history"]

def test_update_nonexistent_task(client, auth_headers):
    response = client.patch(
        "/tasks/99999",
        json={"status": "completed"},
        headers = auth_headers
    )
    assert response.status_code == 404
    assert response.json["error"] == "Task not found"

def test_put_update_task(client, auth_headers, user_id):
    response = client.post(
        "/tasks",
        json = {"title":"A brand new task"},
        headers = auth_headers
    )
    assert response.status_code==201
    
    task_id = response.json["task"]["id"]

    response = client.put(
        f"/tasks/{task_id}",
        json={"status": "in_progress", "title":"A brand new task updated"},
        headers = auth_headers
    )
    assert response.status_code==200
    new_history = get_task_history_repo(task_id, user_id)
    latest_history = new_history["history"][-1]
    assert response.json["task"]["title"]=="A brand new task updated"
    assert response.json["task"]["status"]=="in_progress"
    assert latest_history["new_status"]=="in_progress"
    assert latest_history["old_status"] == "pending"

def test_put_without_status(client, auth_headers):
    response = client.post(
        "/tasks",
        json = {"title":"A brand new task"},
        headers = auth_headers
    )
    assert response.status_code==201
    
    task_id = response.json["task"]["id"]

    response = client.put(
        f"/tasks/{task_id}",
        json={"title":"A brand new task updated again"},
        headers = auth_headers
    )
    assert response.status_code==400
    assert response.json["error"] == "Status is not valid"


def test_put_nonexistent_task(client, auth_headers):
    # Nonexistent task
    response = client.put(
        "/tasks/99999",
        json={"status": "in_progress", "title":"A brand new task updated"},
        headers = auth_headers
    )
    assert response.status_code == 404
    assert response.json["error"] == "Task not found"

def test_put_with_unsupported_field(client, auth_headers):
    response = client.post(
        "/tasks",
        json = {"title":"A brand new task"},
        headers = auth_headers
    )
    assert response.status_code==201
    
    task_id = response.json["task"]["id"]

    response = client.put(
        f"/tasks/{task_id}",
        json={"title":"A brand new task updated again", "progress":"zero"},
        headers = auth_headers
    )
    assert response.status_code==400
    assert response.json["error"] == "Unsupported fields"

def test_put_with_invalid_json(client, auth_headers):
    response = client.post(
        "/tasks",
        json = {"title":"A brand new task"},
        headers = auth_headers
    )
    assert response.status_code==201
    
    task_id = response.json["task"]["id"]

    response = client.put(
        f"/tasks/{task_id}",
        data = "This is not json",
        content_type = "application/json",
        headers = auth_headers
    )
    assert response.status_code==400
    assert response.json["error"] == "Invalid JSON"


def test_delete_task(client, auth_headers, user_id):
    response = client.post(
        "/tasks",
        json = {"title":"A brand new task"},
        headers = auth_headers
    )
    assert response.status_code==201
    
    task_id = response.json["task"]["id"]
    print(f"id---------->{task_id}")

    response = client.delete(f"/tasks/{task_id}",
        headers = auth_headers)

    assert response.status_code==200
    assert response.json["message"] == "Task deleted successfully"

    response = client.get(f"/tasks/{task_id}",
        headers = auth_headers)
    assert response.status_code == 404

    history = get_task_history_repo(task_id, user_id)
    assert history == None

def test_delete_nonexistent_task(client, auth_headers):
    response = client.delete("/tasks/99999",
        headers = auth_headers)
    print(response.json)
    assert response.status_code == 404
    assert response.json['error']=='Resource not found'

def test_row_to_task_with_none():
    result = row_to_task(None)
    assert result is None

def test_patch_task_by_id_nonexistent(client, user_id):
    result = update_task_by_id(99999, "New title", "pending", user_id)
    assert result is None


def test_create_task_history_insert_failure(client, user_id):
    connection = get_db_connection()

    try:
        connection.execute("""
            CREATE TRIGGER fail_history_insert
            BEFORE INSERT ON task_history
            BEGIN
                SELECT RAISE(ABORT, 'Simulated history insertion failure');
            END;
        """)
        connection.commit()
    finally:
        connection.close()

    try:
        create_task("Test rollback", "pending", user_id)
        assert False, "Expected database error was not raised"
    except sqlite3.DatabaseError as e:
        assert "Simulated history insertion failure" in str(e)

    tasks = get_all_tasks()
    assert not any(task["title"] == "Test rollback" for task in tasks)


def test_get_nonexistent_task(client, auth_headers):
    response = client.get("/tasks/99999",
        headers = auth_headers)
    assert response.status_code == 404

def test_create_task_with_invalid_json_structure(client, auth_headers):
    response = client.post(
        "/tasks",
        json=["Learn Flask"],
        headers = auth_headers
    )

    assert response.status_code == 400
    assert response.json["error"] == "Invalid JSON"

def test_create_task_with_empty_title(client, auth_headers):
    response = client.post(
        "/tasks",
        json={"title": ""},
        headers = auth_headers
    )

    assert response.status_code == 400
    assert response.json["error"] == "Title is invalid"


def test_create_task_with_non_string_title(client, auth_headers):
    response = client.post(
        "/tasks",
        json={"title": 123},
        headers = auth_headers
    )

    assert response.status_code == 400
    assert response.json["error"] == "Title is invalid"


@pytest.mark.parametrize("payload", [
    ["Learn Flask"],
    "Learn Flask",
    123
])
def test_create_task_with_non_dict_json(client, payload, auth_headers):
    response = client.post("/tasks", json=payload,
        headers = auth_headers)

    assert response.status_code == 400
    assert response.json["error"] == "Invalid JSON"


def test_create_task_with_malformed_json(client, auth_headers):
    response = client.post(
        "/tasks",
        data="invalid json",
        content_type="application/json",
        headers = auth_headers
    )

    assert response.status_code == 400
    assert response.json["error"] == "Invalid JSON"


def test_create_task_with_unsupported_field(client, auth_headers):
    response = client.post(
        "/tasks",
        json={"title": "Learn Flask", "priority": "high"},
        headers = auth_headers
    )

    assert response.status_code == 400
    assert response.json["error"] == "Unsupported fields"


@pytest.mark.parametrize("title", ["", "   ", 123, None])
def test_create_task_with_invalid_title(client, title, auth_headers):
    response = client.post("/tasks", 
                json={"title": title},
                headers = auth_headers)

    assert response.status_code == 400
    assert response.json["error"] == "Title is invalid"


def test_create_task_database_error(client, monkeypatch, auth_headers, user_id):
    def mock_create_task(title, user_id):
        raise sqlite3.OperationalError("Database error")

    monkeypatch.setattr(
        task_routes,
        "create_task_service",
        mock_create_task
    )

    response = client.post(
        "/tasks",
        json={"title": "Learn Flask"},
        headers = auth_headers
    )

    assert response.status_code == 500
    assert response.json["error"] == (
        "Unable to create task due to a database error"
    )

def test_put_task_with_malformed_json(client, auth_headers):
    response = client.put(
        "/tasks/1",
        data="invalid json",
        content_type="application/json",
        headers = auth_headers
    )

    assert response.status_code == 400
    assert response.json["error"] == "Invalid JSON"


@pytest.mark.parametrize("payload", [
    ["Learn Flask", "completed"],
    "Learn Flask",
    123
])
def test_put_task_with_non_dict_json(client, payload, auth_headers):
    response = client.put("/tasks/1", json=payload,
        headers = auth_headers)

    assert response.status_code == 400
    assert response.json["error"] == "Invalid JSON"


def test_put_task_with_unsupported_field(client, auth_headers):
    response = client.put(
        "/tasks/1",
        json={
            "title": "Learn Flask",
            "status": "completed",
            "priority": "high"
        },
        headers = auth_headers
    )

    assert response.status_code == 400
    assert response.json["error"] == "Unsupported fields"


@pytest.mark.parametrize("title", ["", "   ", 123, None])
def test_put_task_with_invalid_title(client, title, auth_headers):
    response = client.put(
        "/tasks/1",
        json={"title": title, "status": "completed"},
        headers = auth_headers
    )

    assert response.status_code == 400
    assert response.json["error"] == "Title is invalid"


@pytest.mark.parametrize("status", ["", "invalid", 123, None])
def test_put_task_with_invalid_status(client, status, auth_headers):
    response = client.put(
        "/tasks/1",
        json={"title": "Learn Flask", "status": status},
        headers = auth_headers
    )

    assert response.status_code == 400
    assert response.json["error"] == "Status is not valid"


def test_put_task_business_rule_error(client, monkeypatch, auth_headers):
    def mock_update_task(*args):
        raise ValueError("Invalid status transition")

    monkeypatch.setattr(
        task_routes,
        "update_task_service",
        mock_update_task
    )

    response = client.put(
        "/tasks/1",
        json={"title": "Learn Flask", "status": "pending"},
        headers = auth_headers
    )

    assert response.status_code == 400
    assert response.json["message"] == "Invalid status transition"


def test_put_nonexistent_task(client, auth_headers):
    response = client.put(
        "/tasks/99999",
        json={"title": "Learn Flask", "status": "pending"},
        headers = auth_headers
    )

    assert response.status_code == 404

def test_patch_task_with_malformed_json(client, auth_headers):
    response = client.patch(
        "/tasks/1",
        data="invalid json",
        content_type="application/json",
        headers = auth_headers
    )

    assert response.status_code == 400
    assert response.json["error"] == "Invalid Json"


@pytest.mark.parametrize("payload", [
    ["Learn Flask"],
    "Learn Flask",
    123
])
def test_patch_task_with_non_dict_json(client, payload, auth_headers):
    response = client.patch("/tasks/1", json=payload,
        headers = auth_headers)

    assert response.status_code == 400
    assert response.json["error"] == "Invalid JSON"


def test_patch_task_with_empty_json(client, auth_headers):
    response = client.patch("/tasks/1", json={},
        headers = auth_headers)

    assert response.status_code == 400
    assert response.json["error"] == "At least one field is required"


def test_patch_task_with_unsupported_field(client, auth_headers):
    response = client.patch(
        "/tasks/1",
        json={"priority": "high"},
        headers = auth_headers
    )

    assert response.status_code == 400
    assert response.json["error"] == "Unsupported fields"


@pytest.mark.parametrize("title", ["", "   ", 123, None])
def test_patch_task_with_invalid_title(client, title, auth_headers):
    response = client.patch(
        "/tasks/1",
        json={"title": title},
        headers = auth_headers
    )

    assert response.status_code == 400
    assert response.json["error"] == "Title is invalid"


@pytest.mark.parametrize("status", ["", "invalid", 123, None, "done", "pending123"])
def test_patch_task_with_invalid_status(client, status, auth_headers):
    response = client.patch(
        "/tasks/1",
        json={"status": status},
        headers = auth_headers
    )

    assert response.status_code == 400
    assert response.json["error"] == "Status is not valid"


def test_patch_task_business_rule_error(client, monkeypatch, auth_headers):
    def mock_update_task(*args):
        raise ValueError("Invalid status transition")

    monkeypatch.setattr(
        task_routes,
        "update_task_service",
        mock_update_task
    )

    response = client.patch(
        "/tasks/1",
        json={"status": "pending"},
        headers = auth_headers
    )

    assert response.status_code == 400
    assert response.json["message"] == "Invalid status transition"


def test_patch_nonexistent_task(client, auth_headers):
    response = client.patch(
        "/tasks/99999",
        json={"title": "Learn Flask"},
        headers = auth_headers
    )

    assert response.status_code == 404


def test_get_history_for_nonexistent_task(client, auth_headers):
    response = client.get("/tasks/99999/history",
        headers = auth_headers)

    assert response.status_code == 404
