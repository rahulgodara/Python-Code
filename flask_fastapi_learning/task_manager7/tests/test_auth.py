def test_tasks_without_token(client):
    response = client.get("/tasks")
    assert response.status_code == 401


def test_tasks_with_invalid_token(client):
    response = client.get(
        "/tasks",
        headers={
            "Authorization": "Bearer invalid_token"
        }
    )
    
    assert response.status_code == 422

def test_create_task_assigns_authenticated_user(client, auth_headers):
    response = client.post(
        "/tasks",
        json={"title": "Learn JWT"},
        headers = auth_headers
    )

    assert response.status_code == 201
    assert response.json["task"]["user_id"] == 1


def test_create_task_rejects_user_id_from_request(client, auth_headers):
    response = client.post(
        "/tasks",
        json={
            "title": "Learn JWT",
            "user_id": 999
        },
        headers = auth_headers
    )

    assert response.status_code == 400
