from tests.helpers import days_from_today, make_project, make_task, user_id


def test_create_task_has_defaults(client, alice):
    pid = make_project(client, alice)
    task = make_task(client, alice, pid, title="Write docs")
    assert task["status"] == "todo"
    assert task["priority"] == "medium"
    assert task["assignee_id"] is None
    assert task["project_id"] == pid


def test_non_member_cannot_use_project_tasks(client, alice, bob):
    pid = make_project(client, alice)
    res = client.post(f"/api/projects/{pid}/tasks", json={"title": "x"}, headers=bob)
    assert res.status_code == 404
    assert client.get(f"/api/projects/{pid}/tasks", headers=bob).status_code == 404


def test_assignee_must_be_member(client, alice, bob):
    pid = make_project(client, alice)
    bob_id = user_id(client, bob)
    url = f"/api/projects/{pid}/tasks"

    res = client.post(url, json={"title": "x", "assignee_id": bob_id}, headers=alice)
    assert res.status_code == 400

    client.post(f"/api/projects/{pid}/members", json={"username": "bob"}, headers=alice)
    res = client.post(url, json={"title": "x", "assignee_id": bob_id}, headers=alice)
    assert res.status_code == 201
    assert res.json()["assignee_id"] == bob_id


def test_update_task(client, alice):
    pid = make_project(client, alice)
    task = make_task(client, alice, pid)
    res = client.patch(f"/api/tasks/{task['id']}",
                       json={"status": "done", "priority": "high"}, headers=alice)
    assert res.status_code == 200
    assert res.json()["status"] == "done"
    assert res.json()["priority"] == "high"
    assert res.json()["title"] == "A task"  # untouched field stays the same


def test_update_rejects_bad_values(client, alice):
    pid = make_project(client, alice)
    task = make_task(client, alice, pid)
    url = f"/api/tasks/{task['id']}"
    assert client.patch(url, json={"status": "finished"}, headers=alice).status_code == 422
    assert client.patch(url, json={"title": None}, headers=alice).status_code == 422


def test_can_unassign_task(client, alice, bob):
    pid = make_project(client, alice)
    client.post(f"/api/projects/{pid}/members", json={"username": "bob"}, headers=alice)
    task = make_task(client, alice, pid, assignee_id=user_id(client, bob))

    res = client.patch(f"/api/tasks/{task['id']}", json={"assignee_id": None}, headers=alice)
    assert res.status_code == 200
    assert res.json()["assignee_id"] is None


def test_member_can_update_task_but_outsider_cannot(client, alice, bob, carol):
    pid = make_project(client, alice)
    client.post(f"/api/projects/{pid}/members", json={"username": "bob"}, headers=alice)
    task = make_task(client, alice, pid)
    url = f"/api/tasks/{task['id']}"

    assert client.patch(url, json={"status": "in_progress"}, headers=bob).status_code == 200
    assert client.patch(url, json={"status": "done"}, headers=carol).status_code == 404
    assert client.get(url, headers=carol).status_code == 404


def test_delete_task(client, alice):
    pid = make_project(client, alice)
    task = make_task(client, alice, pid)
    url = f"/api/tasks/{task['id']}"
    assert client.delete(url, headers=alice).status_code == 204
    assert client.get(url, headers=alice).status_code == 404


def test_filters_and_search(client, alice):
    pid = make_project(client, alice)
    make_task(client, alice, pid, title="Fix login bug", status="done", priority="high")
    make_task(client, alice, pid, title="Write docs", status="todo", priority="low")
    make_task(client, alice, pid, title="Deploy app", status="todo", priority="high")
    url = f"/api/projects/{pid}/tasks"

    def titles(**params):
        res = client.get(url, params=params, headers=alice)
        assert res.status_code == 200
        return sorted(t["title"] for t in res.json())

    assert len(titles()) == 3
    assert titles(status="done") == ["Fix login bug"]
    assert titles(priority="high") == ["Deploy app", "Fix login bug"]
    assert titles(search="docs") == ["Write docs"]
    assert titles(status="todo", priority="high") == ["Deploy app"]


def test_pagination(client, alice):
    pid = make_project(client, alice)
    for i in range(5):
        make_task(client, alice, pid, title=f"Task {i}")
    url = f"/api/projects/{pid}/tasks"
    assert len(client.get(url, params={"limit": 2}, headers=alice).json()) == 2
    assert len(client.get(url, params={"skip": 4, "limit": 2}, headers=alice).json()) == 1


def test_overdue_filter(client, alice):
    pid = make_project(client, alice)
    make_task(client, alice, pid, title="late", due_date=days_from_today(-2))
    make_task(client, alice, pid, title="late but done", status="done", due_date=days_from_today(-2))
    make_task(client, alice, pid, title="future", due_date=days_from_today(5))
    make_task(client, alice, pid, title="no date")

    res = client.get(f"/api/projects/{pid}/tasks", params={"overdue": True}, headers=alice)
    assert [t["title"] for t in res.json()] == ["late"]


def test_summary(client, alice):
    pid = make_project(client, alice)
    make_task(client, alice, pid, status="todo", due_date=days_from_today(-1))
    make_task(client, alice, pid, status="in_progress")
    make_task(client, alice, pid, status="done")
    make_task(client, alice, pid, status="done")

    summary = client.get(f"/api/projects/{pid}/summary", headers=alice).json()
    assert summary["total_tasks"] == 4
    assert summary["by_status"] == {"todo": 1, "in_progress": 1, "done": 2}
    assert summary["overdue"] == 1


def test_removing_member_unassigns_their_tasks(client, alice, bob):
    pid = make_project(client, alice)
    client.post(f"/api/projects/{pid}/members", json={"username": "bob"}, headers=alice)
    bob_id = user_id(client, bob)
    task = make_task(client, alice, pid, assignee_id=bob_id)

    client.delete(f"/api/projects/{pid}/members/{bob_id}", headers=alice)
    res = client.get(f"/api/tasks/{task['id']}", headers=alice)
    assert res.json()["assignee_id"] is None


def test_deleting_project_removes_its_tasks(client, alice):
    pid = make_project(client, alice)
    task = make_task(client, alice, pid)
    client.delete(f"/api/projects/{pid}", headers=alice)
    assert client.get(f"/api/tasks/{task['id']}", headers=alice).status_code == 404
