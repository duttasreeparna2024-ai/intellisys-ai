"""Comprehensive Automated Test Suite for IntelliSys AI Backend, ML, Security & Local Agent."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))
sys.path.insert(0, str(ROOT_DIR / "local-agent"))

from backend.app.core.config import settings
from backend.app.main import app
from backend.app.services.security_service import compute_shannon_entropy
from ml.train_all import BOTTLENECK_FEATURES, STATIC_PE_FEATURES, THERMAL_FEATURES


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_health_and_overview(client: TestClient):
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["models_loaded"] is True
    assert body["mode"] == "LIVE"
    assert body["live_agent_connected"] is True

    ov = client.get("/api/system/overview")
    assert ov.status_code == 200
    data = ov.json()
    assert data["mode"] == "LIVE"
    assert data["current_frame"]["data_origin"] == "LIVE"
    assert len(data["current_frame"]["processes"]) > 0


def test_simulation_and_ai_diagnosis_with_treeshap(client: TestClient):
    r_cfg = client.post(
        "/api/simulation/configure",
        json={"scenario": "ram_pressure", "intensity": 1.2, "duration_seconds": 60, "seed": 42},
    )
    assert r_cfg.status_code == 200
    assert r_cfg.json()["scenario"] == "ram_pressure"

    diag = client.post("/api/diagnostics/run", json={})
    assert diag.status_code == 200
    d = diag.json()
    assert d["data_origin"] == "SIMULATION"
    assert len(d["shap_contributions"]) == len(BOTTLENECK_FEATURES)
    assert 0.0 <= d["confidence"] <= 1.0
    assert len(d["findings"]) >= 1

    # Verify persisted history & detail endpoint
    hist = client.get("/api/diagnostics/history")
    assert hist.status_code == 200
    assert len(hist.json()) >= 1
    detail = client.get(f"/api/diagnostics/{d['id']}")
    assert detail.status_code == 200
    assert detail.json()["id"] == d["id"]


def test_thermal_forecast_and_uncertainty(client: TestClient):
    r = client.post("/api/thermal/predict", json={"model_name": "xgboost"})
    assert r.status_code == 200
    data = r.json()
    assert data["current_temp_c"] is not None
    assert data["pred_30s_c"] is not None
    assert data["pred_60s_c"] is not None
    assert data["uncertainty_c"] > 0


def test_security_upload_static_analysis_and_entropy(client: TestClient):
    assert compute_shannon_entropy(b"A" * 1024) == 0.0
    assert compute_shannon_entropy(bytes(range(256)) * 4) == 8.0

    # EICAR test string triggers signature match without execution
    eicar = b"X5O!P%@AP[4\\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*"
    r = client.post(
        "/api/security/upload-analyze",
        files={"file": ("../../evil_eicar.txt", eicar, "text/plain")},
    )
    assert r.status_code == 200
    res = r.json()
    assert "/" not in res["filename"] and "\\" not in res["filename"]
    assert res["classification"] == "CONFIRMED SIGNATURE MATCH"
    assert "EICAR_Standard_Test_File" in res["signature_matches"]


def test_security_scan_quarantine_and_restore(client: TestClient):
    client.post(
        "/api/simulation/configure",
        json={"scenario": "simulated_cryptominer", "intensity": 1.0, "seed": 42},
    )
    scan = client.post("/api/security/scan", json={"scan_mode": "quick"})
    assert scan.status_code == 200
    sdata = scan.json()
    assert sdata["findings_count"] >= 1
    finding = sdata["findings"][0]

    # Must reject unconfirmed quarantine
    bad = client.post(
        "/api/security/quarantine",
        json={
            "finding_id": finding["id"],
            "target_name": finding["target_name"],
            "target_path": finding["target_path"],
            "sha256": finding["sha256"],
            "evidence": finding["evidence"],
            "confirmed": False,
        },
    )
    assert bad.status_code == 400

    # Confirmed quarantine + restore
    ok = client.post(
        "/api/security/quarantine",
        json={
            "finding_id": finding["id"],
            "target_name": finding["target_name"],
            "target_path": finding["target_path"],
            "sha256": finding["sha256"],
            "evidence": finding["evidence"],
            "confirmed": True,
        },
    )
    assert ok.status_code == 200
    qid = ok.json()["id"]

    rest = client.post("/api/security/restore", json={"quarantine_id": qid, "confirmed": True})
    assert rest.status_code == 200
    assert rest.json()["status"] == "RESTORED"


def test_protected_process_guard_and_optimization_approval(client: TestClient):
    # Cannot terminate protected OS process System (PID 4)
    r_prot = client.post(
        "/api/system/processes/action",
        json={"pid": 4, "action": "terminate", "confirmed": True},
    )
    assert r_prot.status_code == 403

    # Optimization requires explicit approval
    r_unapproved = client.post(
        "/api/optimization/execute",
        json={"action_keys": ["clear_temp"], "approved": False},
    )
    assert r_unapproved.status_code == 400

    r_ok = client.post(
        "/api/optimization/execute",
        json={"action_keys": ["clear_temp", "purge_standby_ram"], "approved": True},
    )
    assert r_ok.status_code == 200
    assert "before_metrics" in r_ok.json() and "after_metrics" in r_ok.json()


def test_causalmind_counterfactual_and_validation(client: TestClient):
    g = client.get("/api/causal/graph")
    assert g.status_code == 200
    assert len(g.json()["nodes"]) >= 8
    assert len(g.json()["edges"]) >= 8

    cf = client.post(
        "/api/causal/counterfactual",
        json={"intervention_key": "kill_ram_leaker", "intensity": 1.0},
    )
    assert cf.status_code == 200
    assert "counterfactual_outcomes" in cf.json()

    val = client.post(
        "/api/causal/validate",
        json={"intervention_key": "throttle_background", "approved": True},
    )
    assert val.status_code == 200
    assert "prediction_error" in val.json()


def test_nl_investigator_reports_and_drift(client: TestClient):
    nl = client.post("/api/investigator/ask", json={"question": "Why is my computer slow?"})
    assert nl.status_code == 200
    assert len(nl.json()["citations"]) >= 1

    pdf_r = client.get("/api/reports/system_health?format=pdf")
    assert pdf_r.status_code == 200
    assert pdf_r.content[:4] == b"%PDF"

    drift = client.get("/api/models/drift")
    assert drift.status_code == 200
    assert len(drift.json()["features"]) == len(BOTTLENECK_FEATURES)


def test_agent_auth_and_local_agent_collectors(client: TestClient):
    # Unauthenticated agent telemetry must fail
    r_no_auth = client.post("/api/agent/register", json={
        "agent_uid": "test-1", "hostname": "h", "os_name": "Win", "os_version": "11",
        "architecture": "x64", "cpu_model": "i7", "cpu_cores": 8, "total_ram_gb": 16.0
    })
    assert r_no_auth.status_code == 401

    # Local agent telemetry module collects real metrics cleanly
    from telemetry import build_telemetry_payload

    payload = build_telemetry_payload()
    assert "cpu_percent" in payload["metrics"]
    assert "ram_percent" in payload["metrics"]
    assert len(payload["processes"]) > 0

    r_reg = client.post(
        "/api/agent/register",
        json=payload["host_info"],
        headers={"X-Agent-Token": settings.AGENT_PAIRING_TOKEN},
    )
    assert r_reg.status_code == 200

    # Reset back to simulation after agent test
    client.post("/api/system/mode", json={"mode": "SIMULATION"})
    client.post("/api/simulation/reset")


def test_ml_feature_schema_integrity():
    assert len(BOTTLENECK_FEATURES) == 12
    assert len(STATIC_PE_FEATURES) == 9
    assert len(THERMAL_FEATURES) == 8
