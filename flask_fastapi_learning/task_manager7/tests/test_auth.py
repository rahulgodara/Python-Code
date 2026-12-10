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
