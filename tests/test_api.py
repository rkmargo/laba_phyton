import json

import pytest
from fastapi.testclient import TestClient

from app import create_app
from inventory import Inventory


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app(Inventory({"A": 5})))


def reserve(client, rid="r1", sku="A", quantity=5):
    return client.post(
        "/reservations", json={"id": rid, "sku": sku, "quantity": quantity}
    )


# --- успешные операции ---------------------------------------------------


def test_initial_state(client):
    r = client.get("/state")
    assert r.status_code == 200
    assert r.json() == {"available": {"A": 5}, "active_ids": []}


def test_reserve_ok(client):
    r = reserve(client)
    assert r.status_code == 201
    assert r.json() == {"id": "r1"}
    assert client.get("/state").json() == {"available": {"A": 0}, "active_ids": ["r1"]}


def test_cancel_ok_empty_body(client):
    reserve(client)
    r = client.delete("/reservations/r1")
    assert r.status_code == 204
    assert r.content == b""
    assert client.get("/state").json() == {"available": {"A": 5}, "active_ids": []}


def test_active_ids_sorted(client):
    reserve(client, "b", quantity=1)
    reserve(client, "a", quantity=1)
    assert client.get("/state").json()["active_ids"] == ["a", "b"]


# --- бизнес-ошибки -------------------------------------------------------


def test_duplicate_id(client):
    reserve(client, quantity=1)
    r = reserve(client, quantity=1)
    assert r.status_code == 409
    assert r.json() == {"detail": "duplicate_id"}
    assert client.get("/state").json() == {"available": {"A": 4}, "active_ids": ["r1"]}


def test_duplicate_id_after_cancel(client):
    reserve(client, quantity=1)
    client.delete("/reservations/r1")
    r = reserve(client, quantity=1)
    assert r.status_code == 409
    assert r.json() == {"detail": "duplicate_id"}


def test_unknown_sku(client):
    r = reserve(client, sku="Z", quantity=1)
    assert r.status_code == 404
    assert r.json() == {"detail": "unknown_sku"}


@pytest.mark.parametrize("quantity", [0, -3])
def test_invalid_quantity(client, quantity):
    r = reserve(client, quantity=quantity)
    assert r.status_code == 422
    assert r.json() == {"detail": "invalid_quantity"}


def test_insufficient_stock_keeps_state_and_id_free(client):
    r = reserve(client, quantity=6)
    assert r.status_code == 409
    assert r.json() == {"detail": "insufficient_stock"}
    assert client.get("/state").json() == {"available": {"A": 5}, "active_ids": []}
    assert reserve(client, quantity=5).status_code == 201  # ID остался свободным


def test_cancel_not_active(client):
    r = client.delete("/reservations/nope")
    assert r.status_code == 404
    assert r.json() == {"detail": "not_active"}


def test_cancel_twice(client):
    reserve(client)
    assert client.delete("/reservations/r1").status_code == 204
    r = client.delete("/reservations/r1")
    assert r.status_code == 404
    assert r.json() == {"detail": "not_active"}


# --- валидация -----------------------------------------------------------


@pytest.mark.parametrize("missing", ["id", "sku", "quantity"])
def test_missing_field_422(client, missing):
    body = {"id": "r1", "sku": "A", "quantity": 1}
    del body[missing]
    r = client.post("/reservations", json=body)
    assert r.status_code == 422
    assert isinstance(r.json()["detail"], list)  # стандартное тело FastAPI


def test_malformed_json_422(client):
    r = client.post(
        "/reservations",
        content='{"id": "r1", ',
        headers={"Content-Type": "application/json"},
    )
    assert r.status_code == 422
    assert isinstance(r.json()["detail"], list)


@pytest.mark.parametrize("bad_id", ["", "a b", "привет", "r/1"])
def test_bad_id_format_422(client, bad_id):
    r = reserve(client, rid=bad_id, quantity=1)
    assert r.status_code == 422
    assert isinstance(r.json()["detail"], list)


@pytest.mark.parametrize("bad_qty", ["5", 1.5, True])
def test_quantity_must_be_integer(client, bad_qty):
    r = reserve(client, quantity=bad_qty)
    assert r.status_code == 422
    assert isinstance(r.json()["detail"], list)


# --- контрольный сценарий ------------------------------------------------


def test_control_scenario(client):
    assert reserve(client, "r1", quantity=5).status_code == 201

    r = reserve(client, "r2", quantity=1)
    assert r.status_code == 409
    assert r.json() == {"detail": "insufficient_stock"}
    assert client.get("/state").json() == {"available": {"A": 0}, "active_ids": ["r1"]}

    assert client.delete("/reservations/r1").status_code == 204
    assert reserve(client, "r2", quantity=1).status_code == 201

    assert client.get("/state").json() == {"available": {"A": 4}, "active_ids": ["r2"]}


# --- конфигурация --------------------------------------------------------


def test_default_config_loaded(monkeypatch):
    monkeypatch.delenv("APP_CONFIG", raising=False)
    c = TestClient(create_app())
    assert c.get("/state").json() == {"available": {"A": 5}, "active_ids": []}


def test_app_config_env(monkeypatch, tmp_path):
    cfg = tmp_path / "cfg.json"
    cfg.write_text(json.dumps({"stock": {"X": 2, "Y": 7}}))
    monkeypatch.setenv("APP_CONFIG", str(cfg))
    c = TestClient(create_app())
    assert c.get("/state").json() == {"available": {"X": 2, "Y": 7}, "active_ids": []}
