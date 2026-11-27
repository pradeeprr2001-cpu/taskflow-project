from tests.helpers import make_project, make_task


def test_add_and_list_comments(client, alice, bob):
    pid = make_project(client, alice)
    client.post(f"/api/projects/{pid}/members", json={"username": "bob"}, headers=alice)
    task = make_task(client, alice, pid)
    url = f"/api/tasks/{task['id']}/comments"

    res = client.post(url, json={"body": "Looks good"}, headers=bob)
    assert res.status_code == 201
    assert res.json()["author_username"] == "bob"
    client.post(url, json={"body": "Thanks!"}, headers=alice)

    comments = client.get(url, headers=alice).json()
    assert [(c["author_username"], c["body"]) for c in comments] == [
        ("bob", "Looks good"),
        ("alice", "Thanks!"),
    ]


def test_outsider_cannot_comment_or_read(client, alice, carol):
    pid = make_project(client, alice)
    task = make_task(client, alice, pid)
    url = f"/api/tasks/{task['id']}/comments"
    assert client.post(url, json={"body": "hi"}, headers=carol).status_code == 404
    assert client.get(url, headers=carol).status_code == 404


def test_empty_comment_rejected(client, alice):
    pid = make_project(client, alice)
    task = make_task(client, alice, pid)
    res = client.post(f"/api/tasks/{task['id']}/comments", json={"body": ""}, headers=alice)
    assert res.status_code == 422
