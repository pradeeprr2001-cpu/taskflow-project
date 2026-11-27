"""One-command demo: runs a full story through the API and prints every step.

Run:  python demo.py
It uses a temporary database, so nothing is left behind.
"""
import json
import os
import shutil
import tempfile
from datetime import date, timedelta

_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = "sqlite:///" + os.path.join(_tmp, "demo.db").replace("\\", "/")

from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402

Base.metadata.create_all(engine)
client = TestClient(app)


def show(title, res):
    print(f"\n=== {title}")
    print(f"HTTP {res.status_code}")
    try:
        print(json.dumps(res.json(), indent=2)[:700])
    except ValueError:
        print("(no body)")
    return res


def login(username):
    creds = {"username": username, "password": "password123"}
    client.post("/api/auth/register", json=creds)
    token = client.post("/api/auth/login", data=creds).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


try:
    alice = login("alice")
    bob = login("bob")
    carol = login("carol")
    print("Registered and logged in: alice, bob, carol")

    pid = show("1. Alice creates a project", client.post(
        "/api/projects", json={"name": "Website Redesign"}, headers=alice)).json()["id"]

    show("2. Alice adds Bob to the project", client.post(
        f"/api/projects/{pid}/members", json={"username": "bob"}, headers=alice))

    bob_id = client.get("/api/auth/me", headers=bob).json()["id"]
    yesterday = (date.today() - timedelta(days=1)).isoformat()

    t1 = show("3. Alice creates a task and assigns it to Bob (due yesterday)", client.post(
        f"/api/projects/{pid}/tasks", headers=alice,
        json={"title": "Build login page", "priority": "high",
              "assignee_id": bob_id, "due_date": yesterday})).json()["id"]
    client.post(f"/api/projects/{pid}/tasks", headers=alice, json={"title": "Write API docs"})

    show("4. Bob starts working: status -> in_progress", client.patch(
        f"/api/tasks/{t1}", json={"status": "in_progress"}, headers=bob))

    show("5. Bob comments on the task", client.post(
        f"/api/tasks/{t1}/comments", json={"body": "Form layout is done."}, headers=bob))

    show("6. Filter tasks: only overdue ones", client.get(
        f"/api/projects/{pid}/tasks", params={"overdue": True}, headers=alice))

    show("7. Project dashboard summary", client.get(
        f"/api/projects/{pid}/summary", headers=alice))

    show("8. Carol (not a member) tries to open the project -> blocked", client.get(
        f"/api/projects/{pid}", headers=carol))

    show("9. Bob (member, not owner) tries to delete the project -> forbidden", client.delete(
        f"/api/projects/{pid}", headers=bob))

    print("\nDemo finished. Now run the API for real:  python -m uvicorn app.main:app --reload")
finally:
    engine.dispose()
    shutil.rmtree(_tmp, ignore_errors=True)
