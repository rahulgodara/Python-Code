from unittest.mock import patch
import sqlite3
from repositories.task_repository import get_task_history_repo

def test_get_tasks(client):
    response = client.get("/tasks")

    assert response.status_code == 200

def test_get_task_success(client):
    response = client.get("/tasks/1")
    print(response.json)
    assert response.status_code == 200
    assert response.json["task"]["id"] == 1
    assert response.json["task"]["status"] == 'completed'
    assert response.json["task"]["title"] == 'Learn FastAPI properly'

def test_get_task_failure(client):
    response = client.get("/tasks/99999")
    assert response.status_code == 404

def test_create_task_success(client):
    response = client.post(
        "/tasks",
        json={"title": "Learn pytest"}
    )

    print(response.json)

    assert response.status_code == 201
    assert response.json["message"] == "Task created successfully"
    assert response.json["task"]["title"] == "Learn pytest"

def test_create_task_missing_title(client):
    response = client.post(
        "/tasks",
        json={}
    )

    print(response.json)

    assert response.status_code == 400
    assert response.json["error"] == "Title is invalid"

def test_create_task_empty_title(client):
    response = client.post(
        "/tasks",
        json={"title": ""}
    )

    assert response.status_code == 400
    assert response.json["error"] == "Title is invalid"

def test_create_task_whitespace_title(client):
    response = client.post(
        "/tasks",
        json={"title": "     "}
    )

    assert response.status_code == 400
    assert response.json["error"] == "Title is invalid"


def test_create_task_invalid_json(client):
    response = client.post(
        "/tasks",
        data = "This is not json",
        content_type = "application/json"
    )

    assert response.status_code==400
    assert response.json['error']== 'Invalid JSON'

def test_create_task_json_array(client):
    response = client.post(
        "/tasks",
        json=["Learn pytest", "Learn Flask"]
    )

    assert response.status_code==400
    assert response.json['error']== 'Invalid JSON'

def test_create_task_unsupported_field(client):
    response = client.post(
        "/tasks",
        json={"title": "a new task", "priority":"high"}
    )
    print(response.json)
    assert response.status_code==400
    assert response.json['error']== 'Unsupported fields'

def test_create_task_title_number(client):
    response = client.post(
        "/tasks",
        json={"title": 123}
    )
    print(response.json)
    assert response.status_code==400
    assert response.json['error']== 'Title is invalid'

def test_create_task_title_boolean(client):
    response = client.post(
        "/tasks",
        json={"title": True}
    )
    print(response.json)
    assert response.status_code==400
    assert response.json['error']== 'Title is invalid'

def test_create_task_title_null(client):
    response = client.post(
        "/tasks",
        json={"title": None}
    )
    print(response.json)
    assert response.status_code==400
    assert response.json['error']== 'Title is invalid'

def test_create_task_database_error(client):
    with patch(
        "routes.task_routes.create_task_service",
        side_effect=sqlite3.Error("Database error")
    ):
        response = client.post(
            "/tasks",
            json = {"title":"New task"}
        )
    print(response.json)
    assert response.status_code==500
    assert response.json['error']== "Unable to create task due to a database error"

def test_update_task_with_title(client):
    old_history = get_task_history_repo(1)
    print(f"old history -->{old_history}")
    response = client.patch(
        "/tasks/1",
        json={"title": "Learn complete pytest"}
    )

    print(response.json)
    new_history = get_task_history_repo(1)
    print(f"new history -->{new_history}")
    assert response.status_code == 200
    assert response.json["message"] == "Task updated successfully"
    assert response.json["task"]["title"] == "Learn complete pytest"
    assert old_history["history"] == new_history["history"]

def test_update_task_status_creates_history(client):
    response = client.post(
        "/tasks",
        json = {"title":"This is a new task"}
    )
    print(response.json)
    assert response.status_code==201
    id = response.json["task"]["id"]
    print(f"id -------------{id}")
    old_history = get_task_history_repo(id)
    print(f"old history -->{old_history}")
    response = client.patch(
        f"/tasks/{id}",
        json={"status": "in_progress"}
    )
    print(response.json)
    new_history = get_task_history_repo(id)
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

def test_completed_task_cannot_be_changed_to_pending(client):
    response = client.post(
        "/tasks",
        json = {"title":"A brand new task"}
    )
    print(response.json)
    assert response.status_code==201
    
    id = response.json["task"]["id"]
    print(f"id -------------{id}")
    
    old_history = get_task_history_repo(id)
    print(f"old history -->{old_history}")
    
    response = client.patch(
        f"/tasks/{id}",
        json={"status": "completed"}
    )

    assert response.status_code==200
    
    completed_history = get_task_history_repo(id)
    assert len(completed_history["history"]) == len(old_history["history"]) + 1
    latest_history = completed_history["history"][-1]

    assert latest_history["old_status"] == "pending"
    assert latest_history["new_status"] == "completed"

    response = client.patch(
        f"/tasks/{id}",
        json={"status": "pending"}
    )
    print("latest response ----->",response.json)
    new_history = get_task_history_repo(id)

    assert response.status_code == 400
    assert response.json["error"] == "Completed task cannot move back backwards"
    latest_history = new_history["history"][-1]
    
    assert latest_history["old_status"] == "pending"
    assert latest_history["new_status"] == "completed"
    assert new_history["status"]=="completed"
    assert new_history["history"]==completed_history["history"]

def test_in_progress_task_cannot_be_changed_to_pending(client):
    response = client.post(
        "/tasks",
        json = {"title":"A brand new task"}
    )
    assert response.status_code==201
    
    id = response.json["task"]["id"]
    old_history = get_task_history_repo(id)
    
    response = client.patch(
        f"/tasks/{id}",
        json={"status": "in_progress"}
    )

    assert response.status_code==200
    
    in_progress_history = get_task_history_repo(id)
    assert len(in_progress_history["history"]) == len(old_history["history"]) + 1
    
    latest_history = in_progress_history["history"][-1]

    assert latest_history["old_status"] == "pending"
    assert latest_history["new_status"] == "in_progress"

    response = client.patch(
        f"/tasks/{id}",
        json={"status": "pending"}
    )
    
    new_history = get_task_history_repo(id)

    assert response.status_code == 400
    assert response.json["error"] == "In_progress task cannot move back to pending"
    latest_history = new_history["history"][-1]
    
    assert new_history["status"]=="in_progress"
    assert new_history["history"]==in_progress_history["history"]

def test_update_nonexistent_task(client):
    response = client.patch(
        "/tasks/99999",
        json={"status": "completed"}
    )
    assert response.status_code == 404
    assert response.json["error"] == "Task not found"

def test_put_update_task(client):
    response = client.post(
        "/tasks",
        json = {"title":"A brand new task"}
    )
    assert response.status_code==201
    
    id = response.json["task"]["id"]

    response = client.put(
        f"/tasks/{id}",
        json={"status": "in_progress", "title":"A brand new task updated"}
    )
    assert response.status_code==200
    new_history = get_task_history_repo(id)
    latest_history = new_history["history"][-1]
    assert response.json["task"]["title"]=="A brand new task updated"
    assert response.json["task"]["status"]=="in_progress"
    assert latest_history["new_status"]=="in_progress"
    assert latest_history["old_status"] == "pending"

def test_put_without_status(client):
    response = client.post(
        "/tasks",
        json = {"title":"A brand new task"}
    )
    assert response.status_code==201
    
    id = response.json["task"]["id"]

    response = client.put(
        f"/tasks/{id}",
        json={"title":"A brand new task updated again"}
    )
    assert response.status_code==400
    assert response.json["error"] == "Status is not valid"


def test_put_nonexistent_task(client):
    # Nonexistent task
    response = client.put(
        "/tasks/99999",
        json={"status": "in_progress", "title":"A brand new task updated"}
    )
    assert response.status_code == 404
    assert response.json["error"] == "Task not found"

def test_put_with_unsupported_field(client):
    response = client.post(
        "/tasks",
        json = {"title":"A brand new task"}
    )
    assert response.status_code==201
    
    id = response.json["task"]["id"]

    response = client.put(
        f"/tasks/{id}",
        json={"title":"A brand new task updated again", "progress":"zero"}
    )
    assert response.status_code==400
    assert response.json["error"] == "Unsupported fields"

def test_put_with_invalid_json(client):
    response = client.post(
        "/tasks",
        json = {"title":"A brand new task"}
    )
    assert response.status_code==201
    
    id = response.json["task"]["id"]

    response = client.put(
        f"/tasks/{id}",
        data = "This is not json",
        content_type = "application/json"
    )
    assert response.status_code==400
    assert response.json["error"] == "Invalid JSON"


def test_delete_task(client):
    response = client.post(
        "/tasks",
        json = {"title":"A brand new task"}
    )
    assert response.status_code==201
    
    id = response.json["task"]["id"]
    print(f"id---------->{id}")

    response = client.delete(f"/tasks/{id}")

    assert response.status_code==400
    assert response.json["message"] == "Task deleted successfully"

    response = client.get(f"/tasks/{id}")
    assert response.status_code == 404