from tests.helpers import make_project, user_id


def test_create_and_list_only_my_projects(client, alice, bob):
    make_project(client, alice, "Alice project")
    make_project(client, bob, "Bob project")
    res = client.get("/api/projects", headers=alice)
    assert [p["name"] for p in res.json()] == ["Alice project"]


def test_non_member_cannot_see_project(client, alice, bob):
    pid = make_project(client, alice)
    assert client.get(f"/api/projects/{pid}", headers=bob).status_code == 404
    assert client.get(f"/api/projects/{pid}/members", headers=bob).status_code == 404


def test_owner_adds_member_who_then_gets_access(client, alice, bob):
    pid = make_project(client, alice)
    res = client.post(f"/api/projects/{pid}/members", json={"username": "bob"}, headers=alice)
    assert res.status_code == 201
    assert res.json()["role"] == "member"

    assert client.get(f"/api/projects/{pid}", headers=bob).status_code == 200
    members = client.get(f"/api/projects/{pid}/members", headers=alice).json()
    assert {m["username"]: m["role"] for m in members} == {"alice": "owner", "bob": "member"}


def test_add_member_errors(client, alice, bob):
    pid = make_project(client, alice)
    url = f"/api/projects/{pid}/members"
    assert client.post(url, json={"username": "nobody"}, headers=alice).status_code == 404
    assert client.post(url, json={"username": "bob"}, headers=alice).status_code == 201
    assert client.post(url, json={"username": "bob"}, headers=alice).status_code == 409


def test_member_cannot_add_members(client, alice, bob, carol):
    pid = make_project(client, alice)
    client.post(f"/api/projects/{pid}/members", json={"username": "bob"}, headers=alice)
    res = client.post(f"/api/projects/{pid}/members", json={"username": "carol"}, headers=bob)
    assert res.status_code == 403


def test_remove_member(client, alice, bob):
    pid = make_project(client, alice)
    client.post(f"/api/projects/{pid}/members", json={"username": "bob"}, headers=alice)
    bob_id = user_id(client, bob)

    res = client.delete(f"/api/projects/{pid}/members/{bob_id}", headers=alice)
    assert res.status_code == 204
    assert client.get(f"/api/projects/{pid}", headers=bob).status_code == 404


def test_owner_cannot_be_removed(client, alice):
    pid = make_project(client, alice)
    res = client.delete(f"/api/projects/{pid}/members/{user_id(client, alice)}", headers=alice)
    assert res.status_code == 400


def test_only_owner_can_delete_project(client, alice, bob):
    pid = make_project(client, alice)
    client.post(f"/api/projects/{pid}/members", json={"username": "bob"}, headers=alice)

    assert client.delete(f"/api/projects/{pid}", headers=bob).status_code == 403
    assert client.delete(f"/api/projects/{pid}", headers=alice).status_code == 204
    assert client.get(f"/api/projects/{pid}", headers=alice).status_code == 404


def test_invalid_project_name(client, alice):
    res = client.post("/api/projects", json={"name": ""}, headers=alice)
    assert res.status_code == 422
