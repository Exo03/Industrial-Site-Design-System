# Шаг 5: проверка матрицы прав RBAC.
from tests.conftest import register_and_login


async def _make_project(client, headers, **kw):
    payload = {"name": "P", "width": 20, "length": 30}
    payload.update(kw)
    r = await client.post("/api/v1/create_project", headers=headers, json=payload)
    assert r.status_code == 201, r.text
    return r.json()


async def _make_type(client, headers):
    r = await client.post("/api/v1/upload_element_type", headers=headers, json={
        "title": "T", "length": 6, "width": 4, "height": 2,
        "zone_length": 8, "zone_width": 6, "description": "x",
    })
    assert r.status_code == 200, r.text
    return r.json()


async def _add_member(client, headers, project_id, username, role):
    r = await client.post(
        f"/api/v1/project/{project_id}/members",
        headers=headers, json={"username": username, "role": role},
    )
    assert r.status_code in (201, 200), r.text


async def _add_element(client, headers, project_id, type_id):
    r = await client.post("/api/v1/add_element", headers=headers, json={
        "project_id": project_id, "element_type_id": type_id,
        "x": 1, "y": 1, "title": "e", "color": "#000000",
    })
    assert r.status_code == 200, r.text
    return r.json()


async def test_owner_sees_admin_role_in_project(client):
    o = await register_and_login(client, "owner11")
    p = await _make_project(client, o["headers"])
    r = await client.get(f"/api/v1/project/{p['id']}", headers=o["headers"])
    assert r.status_code == 200
    assert r.json()["my_role"] == "admin"
    assert r.json()["owner_id"] == o["user_id"]


async def test_user_projects_includes_shared_projects(client):
    o = await register_and_login(client, "owner12")
    e = await register_and_login(client, "eng12")
    v = await register_and_login(client, "view12")
    p = await _make_project(client, o["headers"])
    await _add_member(client, o["headers"], p["id"], "eng12", "engineer")
    await _add_member(client, o["headers"], p["id"], "view12", "viewer")

    r = await client.get("/api/v1/user_projects", headers=o["headers"])
    ids_o = {x["id"] for x in r.json()}
    assert p["id"] in ids_o

    r = await client.get("/api/v1/user_projects", headers=e["headers"])
    ids_e = {x["id"] for x in r.json()}
    assert p["id"] in ids_e
    assert next(x for x in r.json() if x["id"] == p["id"])["my_role"] == "engineer"

    r = await client.get("/api/v1/user_projects", headers=v["headers"])
    assert any(x["id"] == p["id"] for x in r.json())


async def test_stranger_cannot_read_project(client):
    o = await register_and_login(client, "owner13")
    s = await register_and_login(client, "stranger13")
    p = await _make_project(client, o["headers"])
    r = await client.get(f"/api/v1/project/{p['id']}", headers=s["headers"])
    assert r.status_code == 403


async def test_viewer_cannot_add_element(client):
    o = await register_and_login(client, "owner14")
    v = await register_and_login(client, "view14")
    p = await _make_project(client, o["headers"])
    t = await _make_type(client, o["headers"])
    await _add_member(client, o["headers"], p["id"], "view14", "viewer")
    r = await client.post("/api/v1/add_element", headers=v["headers"], json={
        "project_id": p["id"], "element_type_id": t["id"],
        "x": 1, "y": 1, "title": "e", "color": "#000",
    })
    assert r.status_code == 403


async def test_engineer_can_add_and_move(client):
    o = await register_and_login(client, "owner15")
    e = await register_and_login(client, "eng15")
    p = await _make_project(client, o["headers"])
    t = await _make_type(client, o["headers"])
    await _add_member(client, o["headers"], p["id"], "eng15", "engineer")

    elem = await _add_element(client, e["headers"], p["id"], t["id"])
    r = await client.put("/api/v1/move_element", headers=e["headers"],
                         json={"id": elem["id"], "x": 5.5, "y": 5.5})
    assert r.status_code == 200


async def test_engineer_cannot_delete_project(client):
    o = await register_and_login(client, "owner16")
    e = await register_and_login(client, "eng16")
    p = await _make_project(client, o["headers"])
    await _add_member(client, o["headers"], p["id"], "eng16", "engineer")
    r = await client.delete(f"/api/v1/delete_project/{p['id']}", headers=e["headers"])
    assert r.status_code in (403, 404)


async def test_engineer_cannot_add_member(client):
    o = await register_and_login(client, "owner17")
    e = await register_and_login(client, "eng17")
    v = await register_and_login(client, "view17")
    p = await _make_project(client, o["headers"])
    await _add_member(client, o["headers"], p["id"], "eng17", "engineer")
    r = await client.post(
        f"/api/v1/project/{p['id']}/members",
        headers=e["headers"],
        json={"username": "view17", "role": "viewer"},
    )
    assert r.status_code == 403


async def test_owner_cannot_downgrade_self(client):
    o = await register_and_login(client, "owner18")
    e = await register_and_login(client, "eng18")
    p = await _make_project(client, o["headers"])
    await _add_member(client, o["headers"], p["id"], "eng18", "engineer")
    r = await client.put(
        f"/api/v1/project/{p['id']}/members/{o['user_id']}",
        headers=o["headers"], json={"role": "viewer"},
    )
    assert r.status_code == 400


async def test_change_member_role_and_remove(client):
    o = await register_and_login(client, "owner19")
    e = await register_and_login(client, "eng19")
    p = await _make_project(client, o["headers"])
    await _add_member(client, o["headers"], p["id"], "eng19", "viewer")

    # viewer не может менять элементы
    t = await _make_type(client, o["headers"])
    r = await client.post("/api/v1/add_element", headers=e["headers"], json={
        "project_id": p["id"], "element_type_id": t["id"],
        "x": 1, "y": 1, "title": "e", "color": "#000",
    })
    assert r.status_code == 403

    # повышаем до engineer
    r = await client.put(
        f"/api/v1/project/{p['id']}/members/{e['user_id']}",
        headers=o["headers"], json={"role": "engineer"},
    )
    assert r.status_code == 200
    r = await client.post("/api/v1/add_element", headers=e["headers"], json={
        "project_id": p["id"], "element_type_id": t["id"],
        "x": 1, "y": 1, "title": "e", "color": "#000",
    })
    assert r.status_code == 200

    # удаляем участника
    r = await client.delete(
        f"/api/v1/project/{p['id']}/members/{e['user_id']}", headers=o["headers"],
    )
    assert r.status_code == 204
    r = await client.post("/api/v1/add_element", headers=e["headers"], json={
        "project_id": p["id"], "element_type_id": t["id"],
        "x": 1, "y": 1, "title": "e", "color": "#000",
    })
    assert r.status_code == 403