from tests.helpers import register_and_login


def test_register_login_and_me(client):
    headers = register_and_login(client, "alice")
    res = client.get("/api/auth/me", headers=headers)
    assert res.status_code == 200
    assert res.json()["username"] == "alice"


def test_duplicate_username(client):
    creds = {"username": "alice", "password": "password123"}
    assert client.post("/api/auth/register", json=creds).status_code == 201
    assert client.post("/api/auth/register", json=creds).status_code == 409


def test_wrong_password(client):
    client.post("/api/auth/register", json={"username": "alice", "password": "password123"})
    res = client.post("/api/auth/login", data={"username": "alice", "password": "wrongpass99"})
    assert res.status_code == 401


def test_short_password_rejected(client):
    res = client.post("/api/auth/register", json={"username": "alice", "password": "123"})
    assert res.status_code == 422


def test_protected_route_needs_token(client):
    assert client.get("/api/projects").status_code == 401
    bad = {"Authorization": "Bearer not-a-real-token"}
    assert client.get("/api/projects", headers=bad).status_code == 401
