# Тесты шага 1: габариты Д×Ш×В на сервере (in-memory SQLite через ASGITransport).
from tests.conftest import register_and_login


async def _make_project(client, headers, width=20.5, length=30.5):
    r = await client.post("/api/v1/create_project", headers=headers, json={
        "name": "Полигон", "description": "тест", "width": width, "length": length,
    })
    assert r.status_code == 201, r.text
    return r.json()


async def _make_type(client, headers, **overrides):
    payload = {
        "title": "Котёл", "length": 6.5, "width": 4.5, "height": 3.5,
        "zone_length": 1.0, "zone_width": 1.0, "description": "тестовый тип",
    }
    payload.update(overrides)
    r = await client.post("/api/v1/upload_element_type", headers=headers, json=payload)
    assert r.status_code == 200, r.text
    return r.json()


async def _add_element(client, headers, project_id, type_id, **overrides):
    payload = {
        "project_id": project_id, "element_type_id": type_id,
        "x": 2.5, "y": 3.5, "title": "Котёл №1", "color": "#ff0000",
    }
    payload.update(overrides)
    r = await client.post("/api/v1/add_element", headers=headers, json=payload)
    assert r.status_code == 200, r.text
    return r.json()


async def test_type_stores_height_and_fractional_dims(client):
    u = await register_and_login(client, "owner1")
    t = await _make_type(client, u["headers"])
    assert (t["length"], t["width"], t["height"]) == (6.5, 4.5, 3.5)


async def test_add_element_snapshots_dims_from_type(client):
    u = await register_and_login(client, "owner2")
    p = await _make_project(client, u["headers"])
    t = await _make_type(client, u["headers"])
    e = await _add_element(client, u["headers"], p["id"], t["id"])
    assert (e["length"], e["width"], e["height"]) == (6.5, 4.5, 3.5)
    assert (e["x"], e["y"]) == (2.5, 3.5)


async def test_add_element_explicit_dims_override_type(client):
    u = await register_and_login(client, "owner3")
    p = await _make_project(client, u["headers"])
    t = await _make_type(client, u["headers"])
    e = await _add_element(client, u["headers"], p["id"], t["id"],
                           length=8.0, width=3.0, height=2.5)
    assert (e["length"], e["width"], e["height"]) == (8.0, 3.0, 2.5)


async def test_elements_list_returns_real_dims(client):
    u = await register_and_login(client, "owner4")
    p = await _make_project(client, u["headers"])
    t = await _make_type(client, u["headers"])
    await _add_element(client, u["headers"], p["id"], t["id"])
    r = await client.get(f"/api/v1/project/{p['id']}/elements", headers=u["headers"])
    assert r.status_code == 200, r.text
    elems = r.json()
    assert len(elems) == 1
    assert (elems[0]["length"], elems[0]["width"], elems[0]["height"]) == (6.5, 4.5, 3.5)


async def test_resize_element_full_and_partial(client):
    u = await register_and_login(client, "owner5")
    p = await _make_project(client, u["headers"])
    t = await _make_type(client, u["headers"])
    e = await _add_element(client, u["headers"], p["id"], t["id"])

    r = await client.put("/api/v1/resize_element", headers=u["headers"],
                         json={"id": e["id"], "width": 10.0})
    assert r.status_code == 200, r.text
    b = r.json()
    assert (b["length"], b["width"], b["height"]) == (6.5, 10.0, 3.5)

    r = await client.put("/api/v1/resize_element", headers=u["headers"],
                         json={"id": e["id"], "length": 12.0, "height": 4.0})
    assert r.status_code == 200, r.text
    b = r.json()
    assert (b["length"], b["width"], b["height"]) == (12.0, 10.0, 4.0)


async def test_resize_element_validation(client):
    u = await register_and_login(client, "owner6")
    p = await _make_project(client, u["headers"])
    t = await _make_type(client, u["headers"])
    e = await _add_element(client, u["headers"], p["id"], t["id"])

    r = await client.put("/api/v1/resize_element", headers=u["headers"],
                         json={"id": e["id"], "width": 0})
    assert r.status_code == 422
    r = await client.put("/api/v1/resize_element", headers=u["headers"],
                         json={"id": e["id"]})
    assert r.status_code == 422


async def test_resize_element_forbidden_for_stranger(client):
    owner = await register_and_login(client, "owner7")
    stranger = await register_and_login(client, "stranger7")
    p = await _make_project(client, owner["headers"])
    t = await _make_type(client, owner["headers"])
    e = await _add_element(client, owner["headers"], p["id"], t["id"])

    r = await client.put("/api/v1/resize_element", headers=stranger["headers"],
                         json={"id": e["id"], "width": 5.0})
    assert r.status_code == 403


async def test_add_element_unknown_type_404(client):
    u = await register_and_login(client, "owner8")
    p = await _make_project(client, u["headers"])
    r = await client.post("/api/v1/add_element", headers=u["headers"], json={
        "project_id": p["id"], "element_type_id": 999,
        "x": 1.0, "y": 1.0, "title": "X", "color": "#000000",
    })
    assert r.status_code == 404


async def test_move_element_fractional_coords(client):
    u = await register_and_login(client, "owner9")
    p = await _make_project(client, u["headers"])
    t = await _make_type(client, u["headers"])
    e = await _add_element(client, u["headers"], p["id"], t["id"])
    r = await client.put("/api/v1/move_element", headers=u["headers"],
                         json={"id": e["id"], "x": 10.5, "y": 0.5})
    assert r.status_code == 200, r.text
    assert (r.json()["x"], r.json()["y"]) == (10.5, 0.5)


async def test_project_fractional_size(client):
    u = await register_and_login(client, "owner10")
    p = await _make_project(client, u["headers"], width=20.5, length=30.5)
    assert (p["width"], p["length"]) == (20.5, 30.5)
    r = await client.get(f"/api/v1/project/{p['id']}", headers=u["headers"])
    assert r.status_code == 200, r.text
    assert r.json()["width"] == 20.5