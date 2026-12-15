import json
import logging

import pytest
from fastapi.testclient import TestClient

from app.logging_config import JsonFormatter
from app.main import Settings, create_app


@pytest.fixture
def client(tmp_path):
    settings = Settings(team="Test Team", version="test", db_path=str(tmp_path / "t.db"))
    with TestClient(create_app(settings)) as c:
        yield c


def test_health_returns_ok(client):
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["checks"]["database"] == "ok"
    assert body["team"] == "Test Team"


def test_create_and_follow_link(client):
    r = client.post("/api/links", json={"url": "https://example.com/page"})
    assert r.status_code == 201
    code = r.json()["code"]

    r = client.get(f"/r/{code}", follow_redirects=False)
    assert r.status_code == 307
    assert r.headers["location"] == "https://example.com/page"

    stats = client.get(f"/api/links/{code}").json()
    assert stats["hits"] == 1


def test_custom_code_conflict(client):
    assert (
        client.post("/api/links", json={"url": "https://a.com", "code": "abc"}).status_code == 201
    )
    assert (
        client.post("/api/links", json={"url": "https://b.com", "code": "abc"}).status_code == 409
    )


def test_invalid_url_is_rejected(client):
    assert client.post("/api/links", json={"url": "not a url"}).status_code == 422


def test_unknown_code_returns_404(client):
    assert client.get("/r/nope", follow_redirects=False).status_code == 404
    assert client.get("/api/links/nope").status_code == 404


def test_metrics_endpoint_exposes_request_counter(client):
    client.get("/health")
    r = client.get("/metrics")
    assert r.status_code == 200
    assert 'http_requests_total{method="GET",path="/health",status="200"}' in r.text
    assert "http_request_duration_seconds_bucket" in r.text


def test_injected_failure_returns_500(tmp_path):
    settings = Settings(db_path=str(tmp_path / "t.db"), chaos_error_rate=1.0)
    with TestClient(create_app(settings)) as c:
        r = c.post("/api/links", json={"url": "https://example.com"})
    assert r.status_code == 500
    assert "request_id" in r.json()


def test_log_lines_are_json():
    record = logging.LogRecord("snip", logging.WARNING, __file__, 1, "hello", None, None)
    record.code = "abc"
    line = json.loads(JsonFormatter(team="T").format(record))
    assert line["level"] == "warning"
    assert line["message"] == "hello"
    assert line["code"] == "abc"
    assert line["team"] == "T"


def test_health_returns_503_when_database_fails(client, monkeypatch):
    monkeypatch.setattr("app.storage.LinkStore.ping", lambda self: False)
    r = client.get("/health")
    assert r.status_code == 503
    assert r.json()["status"] == "degraded"
    assert r.json()["checks"]["database"] == "failing"


def test_request_id_is_returned(client):
    r = client.get("/health", headers={"X-Request-ID": "my-test-id"})
    assert r.headers["X-Request-ID"] == "my-test-id"
    # Without the header the app makes its own id.
    assert len(client.get("/health").headers["X-Request-ID"]) == 12


@pytest.mark.parametrize("code", ["ab", "has space", "bad!code", "x" * 33])
def test_invalid_custom_code_is_rejected(client, code):
    r = client.post("/api/links", json={"url": "https://example.com", "code": code})
    assert r.status_code == 422


def test_home_page_shows_team(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "Test Team" in r.text
