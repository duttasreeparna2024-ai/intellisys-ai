"""Complete FastAPI REST + WebSocket API Router for IntelliSys AI & CausalMind AI."""
from __future__ import annotations

import asyncio
import csv
import io
import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Query,
    Response,
    UploadFile,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from backend.app.core.config import LOCAL_AGENT_DIR, ROOT_DIR, RUNTIME_UPLOADS_DIR, settings
from backend.app.core.security import sanitize_filename, verify_agent_token
from backend.app.database.models import (
    Agent,
    AgentSession,
    AuditLog,
    CausalExperiment,
    DiagnosticFinding,
    DiagnosticSession,
    ModelEvaluation,
    ModelRegistry,
    OptimizationAction,
    OptimizationSession,
    QuarantineItem,
    SecurityFinding,
    SecurityScan,
    SystemSnapshot,
    ThermalPrediction,
)
from backend.app.database.session import get_db
from backend.app.schemas.api_schemas import (
    AgentRegisterRequest,
    CounterfactualRequest,
    DiagnosticRunRequest,
    InterventionValidateRequest,
    ModeSwitchRequest,
    NLQueryRequest,
    OptimizationExecuteRequest,
    ProcessActionRequest,
    QuarantineActionRequest,
    QuarantineManageRequest,
    SecurityScanRequest,
    SettingsUpdateRequest,
    SimulationConfigRequest,
    TelemetryIngestRequest,
    ThermalPredictRequest,
)
from backend.app.services.causal_service import causal_service
from backend.app.services.ml_service import ml_service
from backend.app.services.nl_investigator import answer_system_question
from backend.app.services.optimizer_service import (
    audit_optimization_opportunities,
    execute_approved_optimizations,
    run_bounded_benchmark,
)
from backend.app.services.report_service import generate_pdf_report
from backend.app.services.security_service import (
    analyze_file_bytes,
    quarantine_local_file,
    restore_quarantined_file,
    run_security_scan,
)
from backend.app.services.state_store import (
    PROTECTED_PROCESSES,
    SCENARIO_CATALOG,
    state_store,
)

router = APIRouter()


VERIFIED_PAPERS = [
    {
        "id": "cic_malmem_2022",
        "title": "Obfuscated Malware Detection Using Deep Learning & Memory Analysis (CIC-MalMem-2022)",
        "authors": "Carrier, T., Victor, P., Tekeoglu, A., & Lashkari, A. H.",
        "year": 2022,
        "venue": "ICISSP (International Conference on Information Systems Security and Privacy)",
        "objective": "Detect obfuscated malware residing in volatile memory using memory-forensic feature extraction.",
        "algorithm": "Stacked Ensemble / Random Forest / Decision Trees",
        "dataset": "CIC-MalMem-2022 (58,596 memory dump feature records)",
        "findings": "Memory-forensic features expose packed/obfuscated malware invisible to static signatures.",
        "limitations": "Memory-dump features are incompatible with static PE file upload schemas.",
        "relevance": "Informs IntelliSys AI's strict separation between static PE and process/memory feature domains.",
    },
    {
        "id": "ember_2018",
        "title": "EMBER: An Open Dataset for Training Static PE Malware Machine Learning Models",
        "authors": "Anderson, H. S., & Roth, P.",
        "year": 2018,
        "venue": "arXiv preprint arXiv:1804.04637",
        "objective": "Provide standardized static Windows Portable Executable feature vectors for ML malware classification.",
        "algorithm": "LightGBM / Gradient Boosted Decision Trees",
        "dataset": "EMBER (1.1M PE file feature vectors)",
        "findings": "Section entropy, header properties, and import tables achieve strong static detection without execution.",
        "limitations": "High entropy alone produces false positives on packed benign installers.",
        "relevance": "Guides Module 4's static PE analyzer (pefile + Shannon entropy + cautious non-conclusive labeling).",
    },
    {
        "id": "sage_2021",
        "title": "Sage: Practical and Scalable ML-Driven Performance Debugging in Microservices",
        "authors": "Gan, Y., Liang, M., Dev, S., Lo, D., & Delimitrou, C.",
        "year": 2021,
        "venue": "ASPLOS (ACM International Conference on Architectural Support for Programming Languages and Operating Systems)",
        "objective": "Root-cause performance bottlenecks using causal graphical models and counterfactual queries.",
        "algorithm": "Causal Bayesian Networks + Counterfactual Inference",
        "dataset": "Microservice RPC & resource telemetry traces",
        "findings": "Causal dependency graphs isolate root causes more accurately than threshold alerting.",
        "limitations": "Focused on distributed cloud microservices rather than single-host OS/thermal/security diagnostics.",
        "relevance": "Inspires CausalMind AI's counterfactual do-operator digital twin on single-host OS telemetry.",
    },
    {
        "id": "lundberg_shap_2017",
        "title": "A Unified Approach to Interpreting Model Predictions (SHAP)",
        "authors": "Lundberg, S. M., & Lee, S.-I.",
        "year": 2017,
        "venue": "NeurIPS (Advances in Neural Information Processing Systems)",
        "objective": "Compute consistent, locally accurate additive feature attribution values grounded in Shapley theory.",
        "algorithm": "TreeSHAP / KernelSHAP",
        "dataset": "Multiple tabular and medical benchmark datasets",
        "findings": "TreeSHAP yields exact polynomial-time attributions for tree ensembles such as XGBoost.",
        "limitations": "Feature attribution explains model behavior, not necessarily underlying physical causation.",
        "relevance": "Powers IntelliSys AI's exact XGBoost TreeSHAP diagnostic breakdowns paired with CausalMind.",
    },
    {
        "id": "mcmahan_fedavg_2017",
        "title": "Communication-Efficient Learning of Deep Networks from Decentralized Data (FedAvg)",
        "authors": "McMahan, B., Moore, E., Ramage, D., Hampson, S., & y Arcas, B. A.",
        "year": 2017,
        "venue": "AISTATS (Artificial Intelligence and Statistics)",
        "objective": "Train shared predictive models across decentralized clients without uploading raw local data.",
        "algorithm": "Federated Averaging (FedAvg)",
        "dataset": "Decentralized non-IID image and text benchmarks",
        "findings": "Iterative weight averaging converges under non-IID partitions with low communication overhead.",
        "limitations": "Parameter aggregation alone does not provide formal differential privacy guarantees.",
        "relevance": "Drives IntelliSys AI's multi-client non-IID Federated Research Lab.",
    },
]


def _log_audit(db: Session, action: str, target: str, data_origin: str, approved: bool = True, details: Optional[dict] = None) -> None:
    db.add(
        AuditLog(
            actor="local_user",
            action=action,
            target=target,
            data_origin=data_origin,
            approved=approved,
            details=details or {},
        )
    )
    db.commit()


# -----------------------------------------------------------------------------
# Health & System Overview
# -----------------------------------------------------------------------------
@router.get("/api/health")
def health_check() -> Dict[str, Any]:
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "mode": state_store.mode,
        "live_agent_connected": state_store.is_live_agent_connected(),
        "models_loaded": ml_service.bottleneck_bundle is not None,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/api/system/overview")
def system_overview() -> Dict[str, Any]:
    frame = state_store.get_current_telemetry()
    return {
        "mode": state_store.mode,
        "live_agent_connected": state_store.is_live_agent_connected(),
        "scenario": state_store.scenario,
        "intensity": state_store.intensity,
        "current_frame": frame,
        "available_scenarios": SCENARIO_CATALOG,
    }


@router.get("/api/system/telemetry")
def system_telemetry(
    window: str = Query(default="1m", pattern="^(1m|5m|1h|24h)$"),
    origin: Optional[str] = Query(default=None, pattern="^(LIVE|SIMULATION)$"),
) -> Dict[str, Any]:
    limits = {"1m": 60, "5m": 300, "1h": 900, "24h": 1800}
    limit = limits.get(window, 60)
    current = state_store.get_current_telemetry(origin)
    history = state_store.get_history(origin, limit=limit)
    return {
        "mode": state_store.mode,
        "data_origin": current.get("data_origin", state_store.mode),
        "live_agent_connected": state_store.is_live_agent_connected(),
        "window": window,
        "current": current,
        "history": [
            {
                "timestamp": h["timestamp"],
                "cpu_percent": h["metrics"].get("cpu_percent"),
                "ram_percent": h["metrics"].get("ram_percent"),
                "disk_percent": h["metrics"].get("disk_percent"),
                "disk_latency_ms": h["metrics"].get("disk_latency_ms"),
                "cpu_temp_c": h["metrics"].get("cpu_temp_c"),
                "gpu_temp_c": h["metrics"].get("gpu_temp_c"),
                "net_down_mbps": h["metrics"].get("net_down_mbps"),
                "net_up_mbps": h["metrics"].get("net_up_mbps"),
                "health_score": h["metrics"].get("health_score"),
            }
            for h in history
        ],
    }


@router.post("/api/system/mode")
def switch_mode(req: ModeSwitchRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    state_store.set_mode(req.mode)
    _log_audit(db, "MODE_SWITCH", req.mode, req.mode, True, {"live_agent_connected": state_store.is_live_agent_connected()})
    return {
        "mode": state_store.mode,
        "live_agent_connected": state_store.is_live_agent_connected(),
    }


@router.get("/api/system/processes")
def list_processes(
    search: str = "",
    sort_by: str = "cpu_percent",
    order: str = "desc",
) -> Dict[str, Any]:
    frame = state_store.get_current_telemetry()
    procs = list(frame.get("processes", []))
    if search:
        s = search.lower()
        procs = [p for p in procs if s in p.get("name", "").lower() or s in str(p.get("pid", ""))]
    reverse = order.lower() != "asc"
    if procs and sort_by in procs[0]:
        procs.sort(key=lambda p: p.get(sort_by) or 0, reverse=reverse)
    return {
        "data_origin": frame.get("data_origin", state_store.mode),
        "count": len(procs),
        "processes": procs,
    }


@router.post("/api/system/processes/action")
def process_action(req: ProcessActionRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    if not req.confirmed:
        raise HTTPException(status_code=400, detail="Explicit user confirmation is required for process actions.")
    frame = state_store.get_current_telemetry()
    origin = frame.get("data_origin", "SIMULATION")
    proc = next((p for p in frame.get("processes", []) if p["pid"] == req.pid), None)
    if not proc:
        raise HTTPException(status_code=404, detail=f"Process PID {req.pid} not found.")
    pname = proc["name"].lower()
    if proc.get("protected") or pname in PROTECTED_PROCESSES:
        raise HTTPException(status_code=403, detail=f"Protected OS process '{proc['name']}' cannot be modified or terminated.")

    if origin == "SIMULATION":
        if req.action == "terminate":
            state_store.terminated_sim_pids.add(req.pid)
            if req.pid in (4820, 5192):
                state_store.apply_simulated_remediation("isolate_suspicious")
            msg = f"Simulated process {proc['name']} (PID {req.pid}) terminated safely."
        else:
            state_store.lowered_priority_pids.add(req.pid)
            msg = f"Simulated process {proc['name']} (PID {req.pid}) priority lowered to BELOW_NORMAL."
        state_store.step_simulation()
    else:
        import os
        import psutil
        try:
            ps_proc = psutil.Process(req.pid)
            if req.action == "terminate":
                ps_proc.terminate()
                msg = f"Live process {proc['name']} (PID {req.pid}) terminated safely."
            else:
                if os.name == "nt":
                    ps_proc.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
                else:
                    ps_proc.nice(10)
                msg = f"Live process {proc['name']} (PID {req.pid}) priority lowered."
        except psutil.AccessDenied:
            raise HTTPException(status_code=403, detail=f"OS permission denied modifying {proc['name']} (PID {req.pid}).")
        except psutil.NoSuchProcess:
            raise HTTPException(status_code=404, detail=f"Process PID {req.pid} already exited.")

    _log_audit(db, f"PROCESS_{req.action.upper()}", f"{proc['name']} (PID {req.pid})", origin, True)
    return {"status": "ok", "message": msg, "data_origin": origin}


# -----------------------------------------------------------------------------
# Simulation Lab
# -----------------------------------------------------------------------------
@router.get("/api/simulation/scenarios")
def get_scenarios() -> Dict[str, Any]:
    return {"scenarios": SCENARIO_CATALOG, "active": state_store.scenario, "intensity": state_store.intensity}


@router.post("/api/simulation/configure")
def configure_simulation(req: SimulationConfigRequest) -> Dict[str, Any]:
    state_store.configure_simulation(req.scenario, req.intensity, req.seed)
    for _ in range(5):
        frame = state_store.step_simulation()
    return {"status": "ok", "scenario": state_store.scenario, "intensity": state_store.intensity, "frame": frame}


@router.post("/api/simulation/reset")
def reset_simulation() -> Dict[str, Any]:
    state_store.reset_simulation()
    frame = state_store.step_simulation()
    return {"status": "ok", "scenario": state_store.scenario, "frame": frame}


# -----------------------------------------------------------------------------
# AI Root-Cause Diagnostics & TreeSHAP
# -----------------------------------------------------------------------------
@router.post("/api/diagnostics/run")
def run_diagnostics(req: DiagnosticRunRequest = DiagnosticRunRequest(), db: Session = Depends(get_db)) -> Dict[str, Any]:
    frame = state_store.get_current_telemetry(req.data_origin)
    result = ml_service.diagnose(frame)

    session = DiagnosticSession(
        data_origin=result["data_origin"],
        scenario_name=result["scenario_name"],
        primary_bottleneck=result["primary_bottleneck"],
        confidence=result["confidence"],
        anomaly_score=result["anomaly_score"],
        is_anomaly=result["is_anomaly"],
        model_version=result["model_version"],
        summary_text=result["findings"][0]["title"] if result["findings"] else "Diagnostic complete",
        shap_contributions=result["shap_contributions"],
        evidence_snapshot=result["evidence_snapshot"],
        limitations=result["limitations"],
    )
    db.add(session)
    db.flush()

    for f in result["findings"]:
        db.add(
            DiagnosticFinding(
                session_id=session.id,
                rank=f["rank"],
                category=f["category"],
                severity=f["severity"],
                probability=f["probability"],
                title=f["title"],
                evidence=f["evidence"],
                why_it_matters=f["why_it_matters"],
                recommended_action=f["recommended_action"],
                reasoning_type=f["reasoning_type"],
            )
        )
    db.commit()
    db.refresh(session)

    state_store.add_incident(
        category="diagnostic",
        severity="warning" if result["primary_bottleneck"] != "normal" else "info",
        title=f"AI Diagnosis #{session.id}: {result['primary_bottleneck'].replace('_', ' ').title()} ({result['confidence']*100:.1f}%)",
        details={"session_id": session.id, "anomaly_score": result["anomaly_score"]},
        data_origin=result["data_origin"],
    )
    return {"id": session.id, **result}


@router.get("/api/diagnostics/history")
def diagnostics_history(db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    rows = db.query(DiagnosticSession).order_by(DiagnosticSession.created_at.desc()).limit(30).all()
    return [
        {
            "id": r.id,
            "data_origin": r.data_origin,
            "scenario_name": r.scenario_name,
            "primary_bottleneck": r.primary_bottleneck,
            "confidence": r.confidence,
            "anomaly_score": r.anomaly_score,
            "is_anomaly": r.is_anomaly,
            "model_version": r.model_version,
            "summary_text": r.summary_text,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.get("/api/diagnostics/{diag_id}")
def get_diagnostic(diag_id: int, db: Session = Depends(get_db)) -> Dict[str, Any]:
    r = db.query(DiagnosticSession).filter(DiagnosticSession.id == diag_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Diagnostic session not found.")
    return {
        "id": r.id,
        "data_origin": r.data_origin,
        "scenario_name": r.scenario_name,
        "primary_bottleneck": r.primary_bottleneck,
        "confidence": r.confidence,
        "anomaly_score": r.anomaly_score,
        "is_anomaly": r.is_anomaly,
        "model_version": r.model_version,
        "shap_contributions": r.shap_contributions,
        "evidence_snapshot": r.evidence_snapshot,
        "limitations": r.limitations,
        "created_at": r.created_at.isoformat(),
        "findings": [
            {
                "rank": f.rank,
                "category": f.category,
                "severity": f.severity,
                "probability": f.probability,
                "title": f.title,
                "evidence": f.evidence,
                "why_it_matters": f.why_it_matters,
                "recommended_action": f.recommended_action,
            }
            for f in r.findings
        ],
    }


# -----------------------------------------------------------------------------
# Thermal Intelligence
# -----------------------------------------------------------------------------
@router.post("/api/thermal/predict")
def predict_thermal(req: ThermalPredictRequest = ThermalPredictRequest(), db: Session = Depends(get_db)) -> Dict[str, Any]:
    history = state_store.get_history(limit=60)
    pred = ml_service.predict_thermal(history, model_name=req.model_name)
    row = ThermalPrediction(
        data_origin=pred["data_origin"],
        model_name=pred["model_name"],
        model_version=pred["model_version"],
        current_temp_c=pred["current_temp_c"],
        pred_30s_c=pred["pred_30s_c"],
        pred_60s_c=pred["pred_60s_c"],
        pred_5m_c=pred["pred_5m_c"],
        uncertainty_c=pred["uncertainty_c"],
        risk_level=pred["risk_level"],
        is_thermal_anomaly=pred["is_thermal_anomaly"],
        explanation=pred["explanation"],
        sensor_status=pred["sensor_status"],
    )
    db.add(row)
    db.commit()
    return pred


@router.get("/api/thermal/history")
def thermal_history(db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    rows = db.query(ThermalPrediction).order_by(ThermalPrediction.created_at.desc()).limit(25).all()
    return [
        {
            "id": r.id,
            "data_origin": r.data_origin,
            "model_name": r.model_name,
            "current_temp_c": r.current_temp_c,
            "pred_30s_c": r.pred_30s_c,
            "pred_60s_c": r.pred_60s_c,
            "pred_5m_c": r.pred_5m_c,
            "uncertainty_c": r.uncertainty_c,
            "risk_level": r.risk_level,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


# -----------------------------------------------------------------------------
# AI Malware Scanner, Static Upload Analyzer & Quarantine Vault
# -----------------------------------------------------------------------------
@router.post("/api/security/scan")
def security_scan(req: SecurityScanRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    res = run_security_scan(req.scan_mode, req.target_path)
    scan_row = SecurityScan(
        data_origin=res["data_origin"],
        scan_mode=res["scan_mode"],
        target_path=res["target_path"],
        status=res["status"],
        items_scanned=res["items_scanned"],
        items_skipped=res["items_skipped"],
        permission_denied_count=res["permission_denied_count"],
        findings_count=res["findings_count"],
        duration_seconds=res["duration_seconds"],
        scope_report=res["scope_report"],
        completed_at=datetime.now(timezone.utc),
    )
    db.add(scan_row)
    db.flush()

    saved_findings = []
    for f in res["findings"]:
        frow = SecurityFinding(
            scan_id=scan_row.id,
            target_name=f["target_name"],
            target_path=f["target_path"],
            pid=f["pid"],
            sha256=f["sha256"],
            shannon_entropy=f["shannon_entropy"],
            classification=f["classification"],
            detection_category=f["detection_category"],
            risk_score=f["risk_score"],
            ml_probability=f["ml_probability"],
            signature_result=f["signature_result"],
            evidence=f["evidence"],
            explanation=f["explanation"],
            recommended_action=f["recommended_action"],
            status="ACTIVE",
        )
        db.add(frow)
        db.flush()
        saved_findings.append({"id": frow.id, **f, "status": "ACTIVE"})

    db.commit()
    state_store.add_incident(
        category="security",
        severity="critical" if saved_findings else "info",
        title=f"Security {req.scan_mode} scan completed: {len(saved_findings)} finding(s)",
        details={"scan_id": scan_row.id, "items_scanned": res["items_scanned"]},
        data_origin=res["data_origin"],
    )
    return {"scan_id": scan_row.id, **res, "findings": saved_findings}


@router.post("/api/security/upload-analyze")
async def upload_analyze(file: UploadFile = File(...), db: Session = Depends(get_db)) -> Dict[str, Any]:
    safe_name = sanitize_filename(file.filename or "upload.bin")
    data = await file.read()
    if len(data) > settings.MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail=f"File exceeds {settings.MAX_UPLOAD_BYTES // (1024*1024)} MB safety limit.")
    if len(data) == 0:
        raise HTTPException(status_code=400, detail="Empty file uploaded.")

    # Safe temporary write and immediate deletion (never executed)
    temp_path = RUNTIME_UPLOADS_DIR / f"inspect_{int(datetime.now().timestamp())}_{safe_name}"
    try:
        temp_path.write_bytes(data)
        analysis = analyze_file_bytes(data, safe_name)
    finally:
        if temp_path.exists():
            temp_path.unlink(missing_ok=True)

    _log_audit(db, "STATIC_UPLOAD_ANALYZE", safe_name, "STATIC_UPLOAD", True, {"sha256": analysis["sha256"], "classification": analysis["classification"]})
    return analysis


@router.get("/api/security/scans")
def list_scans(db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    rows = db.query(SecurityScan).order_by(SecurityScan.started_at.desc()).limit(20).all()
    return [
        {
            "id": r.id,
            "data_origin": r.data_origin,
            "scan_mode": r.scan_mode,
            "items_scanned": r.items_scanned,
            "items_skipped": r.items_skipped,
            "findings_count": r.findings_count,
            "duration_seconds": r.duration_seconds,
            "scope_report": r.scope_report,
            "started_at": r.started_at.isoformat(),
        }
        for r in rows
    ]


@router.get("/api/security/findings")
def list_findings(db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    rows = db.query(SecurityFinding).order_by(SecurityFinding.detected_at.desc()).limit(50).all()
    return [
        {
            "id": r.id,
            "scan_id": r.scan_id,
            "target_name": r.target_name,
            "target_path": r.target_path,
            "pid": r.pid,
            "sha256": r.sha256,
            "shannon_entropy": r.shannon_entropy,
            "classification": r.classification,
            "detection_category": r.detection_category,
            "risk_score": r.risk_score,
            "ml_probability": r.ml_probability,
            "signature_result": r.signature_result,
            "evidence": r.evidence,
            "explanation": r.explanation,
            "recommended_action": r.recommended_action,
            "status": r.status,
            "detected_at": r.detected_at.isoformat(),
        }
        for r in rows
    ]


@router.post("/api/security/whitelist/{finding_id}")
def whitelist_finding(finding_id: int, db: Session = Depends(get_db)) -> Dict[str, Any]:
    row = db.query(SecurityFinding).filter(SecurityFinding.id == finding_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Finding not found.")
    row.status = "WHITELISTED"
    db.commit()
    _log_audit(db, "SECURITY_WHITELIST", row.target_name, "SECURITY", True)
    return {"status": "WHITELISTED", "id": finding_id}


@router.get("/api/security/quarantine")
def list_quarantine(db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    rows = db.query(QuarantineItem).order_by(QuarantineItem.quarantined_at.desc()).all()
    return [
        {
            "id": r.id,
            "finding_id": r.finding_id,
            "data_origin": r.data_origin,
            "item_name": r.item_name,
            "original_path": r.original_path,
            "vault_path": r.vault_path,
            "sha256": r.sha256,
            "evidence": r.evidence,
            "status": r.status,
            "quarantined_at": r.quarantined_at.isoformat(),
        }
        for r in rows
    ]


@router.post("/api/security/quarantine")
def quarantine_item(req: QuarantineActionRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    if not req.confirmed:
        raise HTTPException(status_code=400, detail="Confirmation required before quarantining items.")
    origin = state_store.mode
    move_res = quarantine_local_file(req.target_path, req.target_name, req.sha256)
    q = QuarantineItem(
        finding_id=req.finding_id,
        data_origin=origin,
        item_name=req.target_name,
        original_path=req.target_path,
        vault_path=move_res["vault_path"],
        sha256=move_res["sha256"],
        evidence=req.evidence,
        status="QUARANTINED",
    )
    db.add(q)
    if req.finding_id:
        f = db.query(SecurityFinding).filter(SecurityFinding.id == req.finding_id).first()
        if f:
            f.status = "QUARANTINED"
    db.commit()
    db.refresh(q)
    _log_audit(db, "QUARANTINE", req.target_name, origin, True, {"sha256": move_res["sha256"]})
    return {"id": q.id, "status": q.status, "sha256": q.sha256, "vault_path": q.vault_path}


@router.post("/api/security/restore")
def restore_item(req: QuarantineManageRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    if not req.confirmed:
        raise HTTPException(status_code=400, detail="Explicit confirmation required to restore quarantined item.")
    q = db.query(QuarantineItem).filter(QuarantineItem.id == req.quarantine_id).first()
    if not q or q.status != "QUARANTINED":
        raise HTTPException(status_code=404, detail="Active quarantine item not found.")
    restore_quarantined_file(q.vault_path or "", q.original_path, q.sha256, q.item_name)
    q.status = "RESTORED"
    q.restored_or_purged_at = datetime.now(timezone.utc)
    if q.finding_id:
        f = db.query(SecurityFinding).filter(SecurityFinding.id == q.finding_id).first()
        if f:
            f.status = "ACTIVE"
    db.commit()
    _log_audit(db, "QUARANTINE_RESTORE", q.item_name, q.data_origin, True)
    return {"status": "RESTORED", "id": q.id}


@router.post("/api/security/purge")
def purge_item(req: QuarantineManageRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    if not req.confirmed:
        raise HTTPException(status_code=400, detail="Explicit confirmation required to permanently purge item.")
    q = db.query(QuarantineItem).filter(QuarantineItem.id == req.quarantine_id).first()
    if not q:
        raise HTTPException(status_code=404, detail="Quarantine item not found.")
    if q.vault_path and not q.vault_path.startswith("SIM_VAULT://"):
        from pathlib import Path

        vp = Path(q.vault_path)
        if vp.exists():
            vp.unlink(missing_ok=True)
    q.status = "PURGED"
    q.restored_or_purged_at = datetime.now(timezone.utc)
    if q.finding_id:
        f = db.query(SecurityFinding).filter(SecurityFinding.id == q.finding_id).first()
        if f:
            f.status = "RESOLVED"
    db.commit()
    _log_audit(db, "QUARANTINE_PURGE", q.item_name, q.data_origin, True)
    return {"status": "PURGED", "id": q.id}


# -----------------------------------------------------------------------------
# Optimization & Benchmark Arena
# -----------------------------------------------------------------------------
@router.post("/api/optimization/audit")
def optimization_audit() -> Dict[str, Any]:
    return audit_optimization_opportunities()


@router.post("/api/optimization/execute")
def optimization_execute(req: OptimizationExecuteRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    try:
        res = execute_approved_optimizations(req.action_keys, req.approved)
    except PermissionError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    sess = OptimizationSession(
        data_origin=res["data_origin"],
        approved_by_user=True,
        before_metrics=res["before_metrics"],
        after_metrics=res["after_metrics"],
        health_delta=res["health_delta"],
        status="COMPLETED",
    )
    db.add(sess)
    db.flush()
    for a in res["actions"]:
        db.add(
            OptimizationAction(
                session_id=sess.id,
                action_key=a["action_key"],
                title=a["title"],
                category=a["category"],
                risk_level=a["risk_level"],
                reversible=a["reversible"],
                executed=a["executed"],
                result_summary=a["result_summary"],
            )
        )
    db.commit()
    _log_audit(db, "OPTIMIZATION_EXECUTE", f"{len(res['actions'])} actions", res["data_origin"], True)
    return {"id": sess.id, **res}


@router.get("/api/optimization/history")
def optimization_history(db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    rows = db.query(OptimizationSession).order_by(OptimizationSession.created_at.desc()).limit(20).all()
    return [
        {
            "id": r.id,
            "data_origin": r.data_origin,
            "before_metrics": r.before_metrics,
            "after_metrics": r.after_metrics,
            "health_delta": r.health_delta,
            "status": r.status,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.post("/api/benchmark/run")
def benchmark_run() -> Dict[str, Any]:
    return run_bounded_benchmark()


# -----------------------------------------------------------------------------
# CausalMind AI — Causal Graph, Counterfactuals & Intervention Validation Lab
# -----------------------------------------------------------------------------
@router.get("/api/causal/graph")
def get_causal_graph() -> Dict[str, Any]:
    history = state_store.get_history(limit=45)
    return causal_service.build_causal_graph(history)


@router.post("/api/causal/counterfactual")
def run_counterfactual(req: CounterfactualRequest) -> Dict[str, Any]:
    frame = state_store.get_current_telemetry()
    try:
        return causal_service.run_counterfactual(frame, req.intervention_key, req.intensity)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/api/causal/interventions")
def get_ranked_interventions() -> List[Dict[str, Any]]:
    frame = state_store.get_current_telemetry()
    return causal_service.rank_interventions(frame)


@router.post("/api/causal/validate")
def validate_intervention(req: InterventionValidateRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    if not req.approved:
        raise HTTPException(status_code=400, detail="Explicit user approval is required before intervention validation.")
    before_frame = state_store.get_current_telemetry()
    cf = causal_service.run_counterfactual(before_frame, req.intervention_key, 1.0)
    origin = before_frame.get("data_origin", "SIMULATION")

    if origin == "SIMULATION":
        after_frame = state_store.apply_simulated_remediation(req.intervention_key)
    else:
        after_frame = state_store.get_current_telemetry("LIVE")

    bm = before_frame["metrics"]
    am = after_frame["metrics"]
    actual_deltas = {
        "cpu_delta": round(float(am["cpu_percent"]) - float(bm["cpu_percent"]), 2),
        "ram_delta": round(float(am["ram_percent"]) - float(bm["ram_percent"]), 2),
        "disk_latency_delta": round(float(am.get("disk_latency_ms") or 0) - float(bm.get("disk_latency_ms") or 0), 2),
        "health_delta": round(float(am["health_score"]) - float(bm["health_score"]), 2),
    }
    pred_health_d = cf["counterfactual_outcomes"]["health_score_delta"]
    pred_err = round(abs(pred_health_d - actual_deltas["health_delta"]), 2)

    exp = CausalExperiment(
        data_origin=origin,
        scenario_name=before_frame.get("scenario_name", "unknown"),
        root_cause_node=cf["title"],
        intervention_name=req.intervention_key,
        predicted_deltas={
            "cpu_delta": cf["counterfactual_outcomes"]["cpu_percent"]["expected_delta"],
            "ram_delta": cf["counterfactual_outcomes"]["ram_percent"]["expected_delta"],
            "disk_latency_delta": cf["counterfactual_outcomes"]["disk_latency_ms"]["expected_delta"],
            "health_delta": pred_health_d,
        },
        actual_deltas=actual_deltas,
        prediction_error=pred_err,
        uncertainty=2.4,
        model_version="causalmind-scm-v2.4.0",
        conditions={"intensity": state_store.intensity, "mode": origin},
    )
    db.add(exp)
    db.commit()
    db.refresh(exp)
    _log_audit(db, "CAUSALMIND_VALIDATE", req.intervention_key, origin, True, {"prediction_error": pred_err})
    return {
        "id": exp.id,
        "data_origin": origin,
        "predicted": exp.predicted_deltas,
        "actual": exp.actual_deltas,
        "prediction_error": pred_err,
        "model_version": exp.model_version,
        "created_at": exp.created_at.isoformat(),
    }


@router.get("/api/causal/experiments")
def list_causal_experiments(db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    rows = db.query(CausalExperiment).order_by(CausalExperiment.created_at.desc()).limit(25).all()
    return [
        {
            "id": r.id,
            "data_origin": r.data_origin,
            "scenario_name": r.scenario_name,
            "intervention_name": r.intervention_name,
            "predicted_deltas": r.predicted_deltas,
            "actual_deltas": r.actual_deltas,
            "prediction_error": r.prediction_error,
            "model_version": r.model_version,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


# -----------------------------------------------------------------------------
# ML Models, Drift Detection & Research Lab
# -----------------------------------------------------------------------------
@router.get("/api/models")
def list_models(db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    rows = db.query(ModelRegistry).all()
    return [
        {
            "id": r.id,
            "model_name": r.model_name,
            "model_version": r.model_version,
            "task_type": r.task_type,
            "dataset_name": r.dataset_name,
            "feature_schema": r.feature_schema,
            "inference_time_ms": r.inference_time_ms,
            "is_approved": r.is_approved,
            "trained_at": r.trained_at.isoformat(),
        }
        for r in rows
    ]


@router.get("/api/models/evaluations")
def get_model_evaluations() -> Dict[str, Any]:
    return ml_service.eval_report


@router.get("/api/models/drift")
def get_model_drift() -> Dict[str, Any]:
    history = state_store.get_history(limit=60)
    return ml_service.compute_drift_report(history)


@router.post("/api/models/predict")
def direct_model_predict() -> Dict[str, Any]:
    frame = state_store.get_current_telemetry()
    return ml_service.diagnose(frame)


@router.get("/api/research/papers")
def get_research_papers() -> Dict[str, Any]:
    return {
        "papers": VERIFIED_PAPERS,
        "research_gap_matrix": [
            {
                "area": "Performance Monitoring",
                "limitation": "Threshold alerts inspect CPU/RAM/Disk independently without resolving interacting root causes.",
                "contribution": "Cross-domain telemetry + TreeSHAP + CausalMind SCM root-cause investigation.",
            },
            {
                "area": "Malware Detection",
                "limitation": "Models trained on memory-dump features are sometimes misapplied to static uploads.",
                "contribution": "Strict domain separation between static PE/entropy models and process behavioural heuristics.",
            },
            {
                "area": "Thermal Prediction",
                "limitation": "Temperature gauges react only after throttling has already occurred.",
                "contribution": "Multi-horizon (30s/60s/5m) thermal regressors with explicit forecast uncertainty intervals.",
            },
            {
                "area": "System Optimization",
                "limitation": "One-click cleaners often claim speedups without measured before/after validation.",
                "contribution": "Human-in-the-loop optimization + counterfactual prediction error tracking.",
            },
            {
                "area": "Anomaly Detection",
                "limitation": "Unsupervised anomaly scores lack human-understandable explanations.",
                "contribution": "Isolation Forest & Self-Supervised Autoencoder paired with TreeSHAP and NL Investigator.",
            },
        ],
    }


@router.get("/api/research/datasets")
def get_research_datasets(dataset: str = "bottleneck") -> Dict[str, Any]:
    return ml_service.get_dataset_eda(dataset)


@router.post("/api/research/datasets/upload")
async def upload_research_csv(file: UploadFile = File(...)) -> Dict[str, Any]:
    raw = await file.read()
    if len(raw) > 5 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="CSV upload exceeds 5 MB limit.")
    try:
        text = raw.decode("utf-8", errors="replace")
        reader = list(csv.DictReader(io.StringIO(text)))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid CSV format: {exc}")
    if not reader:
        raise HTTPException(status_code=400, detail="CSV contains no data rows.")
    cols = list(reader[0].keys())
    missing = {c: sum(1 for r in reader if r.get(c, "") == "") for c in cols}
    return {
        "filename": sanitize_filename(file.filename or "dataset.csv"),
        "rows": len(reader),
        "columns": cols,
        "missing_values": missing,
        "preview_rows": reader[:10],
    }


# -----------------------------------------------------------------------------
# Natural Language Investigator, Incidents & Downloadable Reports
# -----------------------------------------------------------------------------
@router.post("/api/investigator/ask")
def ask_investigator(req: NLQueryRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    return answer_system_question(req.question, db)


@router.get("/api/incidents")
def get_incidents() -> Dict[str, Any]:
    return {"incidents": list(state_store.incidents)}


@router.get("/api/reports/{report_type}")
def download_report(
    report_type: str,
    format: str = Query(default="pdf", pattern="^(pdf|json)$"),
    db: Session = Depends(get_db),
):
    frame = state_store.get_current_telemetry()
    origin = frame.get("data_origin", "SIMULATION")
    diag = ml_service.diagnose(frame)
    thermal = ml_service.predict_thermal(state_store.get_history(limit=30))

    payload = {
        "report_type": report_type,
        "data_origin": origin,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "host_info": frame.get("host_info"),
        "metrics": frame.get("metrics"),
        "diagnostic": diag,
        "thermal": thermal,
        "model_evaluations": ml_service.eval_report,
    }
    if format == "json":
        return Response(
            content=json.dumps(payload, indent=2),
            media_type="application/json",
            headers={"Content-Disposition": f"attachment; filename=intellisys_{report_type}_report.json"},
        )

    m = frame.get("metrics", {})
    sections = [
        {
            "heading": "1. System Snapshot & Telemetry Measurements",
            "rows": [
                ["Metric", "Measured Value", "Notes"],
                ["AI Health Score", f"{m.get('health_score')} / 100", "Application-defined weighted indicator"],
                ["CPU Utilization / Freq", f"{m.get('cpu_percent')}% @ {m.get('cpu_freq_ghz')} GHz", f"{m.get('process_count')} active processes"],
                ["Memory (RAM) & Swap", f"{m.get('ram_percent')}% ({m.get('ram_used_gb')} GB)", f"Swap: {m.get('swap_percent')}%"],
                ["Disk Activity & Latency", f"{m.get('disk_percent')}% | {m.get('disk_latency_ms')} ms", f"R: {m.get('disk_read_mbps')} / W: {m.get('disk_write_mbps')} MB/s"],
                ["Thermal Readings", f"CPU {m.get('cpu_temp_c')}°C | GPU {m.get('gpu_temp_c')}°C", thermal["sensor_status"]],
            ],
        },
        {
            "heading": "2. AI Root-Cause Diagnosis & TreeSHAP Attributions",
            "text": f"Primary Diagnosis: <b>{diag['primary_bottleneck']}</b> (Confidence: {diag['confidence']*100:.1f}%, Uncertainty: {diag['uncertainty']*100:.1f}%, Model: {diag['model_version']}).",
            "rows": [["Feature", "Observed", "TreeSHAP Value", "Impact %"]]
            + [
                [s["feature"], str(s["observed_value"]), str(s["shap_value"]), f"{s['impact_percent']}%"]
                for s in diag["shap_contributions"][:6]
            ],
        },
        {
            "heading": "3. Thermal Forecast & Recommendations",
            "text": f"Forecasts: +30s={thermal['pred_30s_c']}°C, +60s={thermal['pred_60s_c']}°C, +5m={thermal['pred_5m_c']}°C (±{thermal['uncertainty_c']}°C). {thermal['explanation']}",
        },
    ]

    pdf_bytes = generate_pdf_report(
        title=f"{report_type.replace('_', ' ').title()} Report",
        data_origin=origin,
        sections=sections,
        limitations=diag["limitations"],
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=intellisys_{report_type}_report.pdf"},
    )


# -----------------------------------------------------------------------------
# Local Agent Pairing, Telemetry Ingest, Download & Settings
# -----------------------------------------------------------------------------
@router.post("/api/agent/register")
def register_agent(
    req: AgentRegisterRequest,
    _token: str = Depends(verify_agent_token),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    agent = db.query(Agent).filter(Agent.agent_uid == req.agent_uid).first()
    if not agent:
        agent = Agent(
            agent_uid=req.agent_uid,
            hostname=req.hostname,
            os_name=req.os_name,
            os_version=req.os_version,
            architecture=req.architecture,
            cpu_model=req.cpu_model,
            cpu_cores=req.cpu_cores,
            total_ram_gb=req.total_ram_gb,
            token_fingerprint=settings.AGENT_PAIRING_TOKEN[:8] + "***",
            status="paired",
        )
        db.add(agent)
        db.flush()
    else:
        agent.hostname = req.hostname
        agent.last_seen_at = datetime.now(timezone.utc)
        agent.status = "paired"

    sess = AgentSession(agent_id=agent.id, mode="LIVE", is_active=True)
    db.add(sess)
    db.commit()
    return {"status": "paired", "agent_id": agent.id, "agent_uid": agent.agent_uid}


@router.post("/api/agent/telemetry")
def ingest_agent_telemetry(
    req: TelemetryIngestRequest,
    _token: str = Depends(verify_agent_token),
) -> Dict[str, Any]:
    frame = state_store.ingest_live_telemetry(req.model_dump())
    return {"status": "ok", "health_score": frame["metrics"]["health_score"]}


@router.get("/api/agent/download")
def download_agent_script():
    agent_file = LOCAL_AGENT_DIR / "agent.py"
    if not agent_file.exists():
        raise HTTPException(status_code=404, detail="local-agent/agent.py not found.")
    return PlainTextResponse(
        content=agent_file.read_text(encoding="utf-8"),
        headers={"Content-Disposition": "attachment; filename=agent.py"},
    )


@router.get("/api/settings")
def get_settings() -> Dict[str, Any]:
    return {
        "settings": state_store.settings_state,
        "pairing_token_hint": settings.AGENT_PAIRING_TOKEN[:10] + "...",
        "pairing_token_dev": settings.AGENT_PAIRING_TOKEN,
        "privacy_disclosure": {
            "collected": "CPU/RAM/Disk/Network counters, running process names/PIDs/paths, optional thermal sensors via OS APIs.",
            "never_collected": "Browser cookies, saved passwords, personal document contents, keystrokes.",
            "storage": "Local SQLite database (intellisys.db) on this machine; nothing is transmitted to external third-party servers.",
        },
    }


@router.put("/api/settings")
def update_settings(req: SettingsUpdateRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    for k, v in req.model_dump(exclude_none=True).items():
        state_store.settings_state[k] = v
    _log_audit(db, "SETTINGS_UPDATE", "user_preferences", state_store.mode, True)
    return {"status": "ok", "settings": state_store.settings_state}


@router.delete("/api/settings/data")
def purge_user_history(db: Session = Depends(get_db)) -> Dict[str, Any]:
    db.query(DiagnosticFinding).delete()
    db.query(DiagnosticSession).delete()
    db.query(ThermalPrediction).delete()
    db.query(SecurityFinding).delete()
    db.query(SecurityScan).delete()
    db.query(OptimizationAction).delete()
    db.query(OptimizationSession).delete()
    db.query(CausalExperiment).delete()
    db.commit()
    state_store.incidents.clear()
    return {"status": "deleted", "message": "All diagnostic, thermal, scan, and optimization history cleared."}


# -----------------------------------------------------------------------------
# Live WebSocket Stream (/ws/telemetry)
# -----------------------------------------------------------------------------
@router.websocket("/ws/telemetry")
async def ws_telemetry(websocket: WebSocket):
    origin = websocket.headers.get("origin")
    if origin and origin not in settings.cors_origin_list and not origin.startswith("http://localhost"):
        await websocket.close(code=1008)
        return
    await websocket.accept()
    try:
        while True:
            if state_store.mode == "SIMULATION":
                frame = state_store.step_simulation()
            else:
                frame = state_store.get_current_telemetry("LIVE")
            await websocket.send_json(
                {
                    "type": "telemetry",
                    "mode": state_store.mode,
                    "live_agent_connected": state_store.is_live_agent_connected(),
                    "frame": frame,
                }
            )
            interval = float(state_store.settings_state.get("telemetry_interval_seconds", 1.0))
            await asyncio.sleep(max(0.5, min(5.0, interval)))
    except WebSocketDisconnect:
        return
