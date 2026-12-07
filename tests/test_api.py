import pandas as pd

from tests.conftest import TEST_API_KEY

AUTH = {"X-API-Key": TEST_API_KEY}


def _active_and_retired(client):
    models = client.get("/models").json()
    active = next(m for m in models if m["is_active"])
    retired = next((m for m in models if not m["is_active"]), None)
    return active, retired


def test_health(api_client):
    r = api_client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["database"] == "ok" and body["model_loaded"] is True
    assert body["data"]["is_real_data"] is False and "SINTÉTICOS" in body["data"]["disclaimer"]
    assert "X-Request-ID" in r.headers


def test_catalog(api_client):
    brands = api_client.get("/brands").json()
    assert len(brands) == 8 and all(b["n_models"] >= 1 for b in brands)
    samsung = api_client.get("/models", params={"brand": "Samsung"}).json()
    assert samsung and all(m["brand"] == "Samsung" for m in samsung)


def test_sales_filters_and_validation(api_client):
    r = api_client.get("/sales", params={"brand": "Apple", "start": "2024-01-01", "end": "2024-06-01"})
    assert r.status_code == 200
    items = r.json()["items"]
    assert items and all(i["brand"] == "Apple" and "2024-01-01" <= i["period"] <= "2024-06-01" for i in items)
    assert api_client.get("/sales", params={"start": "2024-06-01", "end": "2024-01-01"}).status_code == 422
    assert api_client.get("/sales", params={"start": "no-es-fecha"}).status_code == 422
    assert api_client.get("/sales", params={"limit": 0}).status_code == 422


def test_prediction_requires_api_key(api_client):
    active, _ = _active_and_retired(api_client)
    payload = {"brand": active["brand"], "model": active["name"], "horizon": 2}
    assert api_client.post("/predictions", json=payload).status_code == 401
    assert api_client.post("/predictions", json=payload, headers={"X-API-Key": "incorrecta"}).status_code == 401


def test_prediction_flow_persists(api_client):
    active, _ = _active_and_retired(api_client)
    before = api_client.get("/predictions").json()["total"]
    r = api_client.post("/predictions", json={"brand": active["brand"], "model": active["name"], "horizon": 3},
                        headers=AUTH)
    assert r.status_code == 201, r.text
    body = r.json()
    assert len(body["forecast"]) == 3 and body["data"]["data_origin"] == "SYNTHETIC_DEMO"
    assert all(f["lower_80"] <= f["predicted_units"] <= f["upper_80"] for f in body["forecast"])
    hist = api_client.get("/predictions", params={"brand": active["brand"], "model": active["name"]}).json()
    assert hist["total"] == before + 3
    assert {i["request_id"] for i in hist["items"]} >= {body["request_id"]}


def test_prediction_input_validation(api_client):
    active, retired = _active_and_retired(api_client)
    bad = [{"brand": active["brand"], "model": active["name"], "horizon": 4},
           {"brand": active["brand"], "model": active["name"], "horizon": 0},
           {"brand": "", "model": active["name"]},
           {"brand": "   ", "model": active["name"]},
           {"model": active["name"]}]
    for payload in bad:
        assert api_client.post("/predictions", json=payload, headers=AUTH).status_code == 422, payload
    r = api_client.post("/predictions", json={"brand": "Samsung", "model": "No Existe"}, headers=AUTH)
    assert r.status_code == 404
    if retired:
        r = api_client.post("/predictions", json={"brand": retired["brand"], "model": retired["name"]}, headers=AUTH)
        assert r.status_code == 409 and "descontinuado" in r.json()["detail"]


def test_metrics_and_model_info(api_client):
    m = api_client.get("/metrics").json()
    assert {"test", "test_best_baseline", "backtest_comparison", "test_by_horizon"} <= set(m)
    assert m["data"]["is_real_data"] is False
    info = api_client.get("/model-info").json()
    assert info["max_horizon"] == 3 and "SINTÉTICOS" in info["limitations"][0]


def test_market_context_empty_then_loaded(api_client, tmp_path):
    r = api_client.get("/market-context").json()
    assert r["available"] is False and r["items"] == []
    from backend.app.database.session import get_sessionmaker
    from backend.app.services.data_loader import load_market_context
    df = pd.DataFrame({"source": "Prueba", "source_url": "https://example.org", "region": "Global",
                       "period": ["2021-Q1", "2021-Q1"], "brand": ["X", "Y"], "shipments_millions": [3.0, 1.0],
                       "year": 2021, "quarter": 1, "share_pct": [75.0, 25.0]})
    with get_sessionmaker()() as db:
        load_market_context(db, df)
    r = api_client.get("/market-context").json()
    assert r["available"] and r["data_type"] == "MARKET_SHIPMENTS" and len(r["items"]) == 2
    assert "NO son ventas" in r["note"]
    with get_sessionmaker()() as db:
        load_market_context(db, df.iloc[0:0])


def test_inventory_plan(api_client):
    active, _ = _active_and_retired(api_client)
    payload = {"brand": active["brand"], "model": active["name"], "stock_on_hand": 0, "lead_time_months": 2}
    assert api_client.post("/inventory/plan", json=payload).status_code == 401
    r = api_client.post("/inventory/plan", json=payload, headers=AUTH)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["suggested_order_units"] >= body["expected_demand_lead_time"] - 1
    assert api_client.post("/inventory/plan", json={**payload, "stock_on_hand": -1}, headers=AUTH).status_code == 422


def test_docs_available(api_client):
    assert api_client.get("/docs").status_code == 200
    spec = api_client.get("/openapi.json").json()
    assert {"/health", "/brands", "/models", "/sales", "/predictions", "/metrics", "/model-info"} <= set(spec["paths"])
