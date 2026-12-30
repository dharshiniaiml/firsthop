"""Needs a database: set DATABASE_URL. Skipped otherwise. Clears its tables."""
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import pytest

URL = os.environ.get("DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="DATABASE_URL not set")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))


@pytest.fixture
def client(monkeypatch):
    import psycopg
    from fastapi.testclient import TestClient
    from seed_db import seed_case

    from firsthop.api import app
    monkeypatch.setenv("FIRSTHOP_API_KEY", "test-only")
    with psycopg.connect(URL, autocommit=True) as c:
        seed_case(c)
    return TestClient(app, headers={"X-API-Key": "test-only"})


def test_key_is_required(client):
    assert client.get("/complaints/C1/plan", headers={"X-API-Key": "no"}).status_code == 401


def test_plan_hold_and_replan(client):
    before = client.get("/complaints/C1/plan").json()
    top = before["plan"][0]
    r = client.post("/complaints/C1/holds", json={"account_id": top["account_id"], "approved_by": "Officer 1"})
    assert r.status_code == 201
    after = client.get("/complaints/C1/plan").json()
    assert after["on_hold"] == pytest.approx(top["hold_amount"], abs=0.02)
    assert top["account_id"] not in [i["account_id"] for i in after["plan"]]
    parts = after["on_hold"] + after["exited"] + sum(i["hold_amount"] for i in after["plan"])
    assert parts <= after["stolen"] + 0.05


def test_hold_needs_a_named_officer(client):
    a = client.get("/complaints/C1/plan").json()["plan"][0]["account_id"]
    assert client.post("/complaints/C1/holds", json={"account_id": a, "approved_by": ""}).status_code == 422


def test_two_officers_cannot_hold_the_same_money_twice(client):
    import psycopg

    from firsthop import service
    top = client.get("/complaints/C1/plan").json()["plan"][0]

    def go(name):
        with psycopg.connect(URL, autocommit=True) as c:
            try:
                return service.place_hold(c, "C1", top["account_id"], name, datetime.now(timezone.utc))
            except service.Conflict:
                return None
    with ThreadPoolExecutor(8) as ex:
        done = [x for x in ex.map(go, [f"Officer {i}" for i in range(8)]) if x]
    assert len(done) == 1
    with psycopg.connect(URL) as c:
        assert float(c.execute("SELECT sum(amount) FROM holds").fetchone()[0]) == pytest.approx(top["hold_amount"])
