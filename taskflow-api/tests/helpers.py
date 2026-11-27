from datetime import date, timedelta


def register_and_login(client, username: str) -> dict:
    creds = {"username": username, "password": "password123"}
    res = client.post("/api/auth/register", json=creds)
    assert res.status_code == 201, res.text
    res = client.post("/api/auth/login", data=creds)
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def user_id(client, headers) -> int:
    return client.get("/api/auth/me", headers=headers).json()["id"]


def make_project(client, headers, name: str = "Website") -> int:
    res = client.post("/api/projects", json={"name": name}, headers=headers)
    assert res.status_code == 201, res.text
    return res.json()["id"]


def make_task(client, headers, project_id: int, **fields) -> dict:
    body = {"title": "A task", **fields}
    res = client.post(f"/api/projects/{project_id}/tasks", json=body, headers=headers)
    assert res.status_code == 201, res.text
    return res.json()


def days_from_today(days: int) -> str:
    return (date.today() + timedelta(days=days)).isoformat()
