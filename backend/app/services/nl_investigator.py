"""Natural Language System Investigator grounded strictly in live/simulated telemetry and DB records."""
from __future__ import annotations

from typing import Any, Dict, List

from sqlalchemy.orm import Session

from backend.app.database.models import DiagnosticSession, SecurityFinding
from backend.app.services.ml_service import ml_service
from backend.app.services.optimizer_service import audit_optimization_opportunities
from backend.app.services.state_store import state_store


def answer_system_question(question: str, db: Session) -> Dict[str, Any]:
    q = question.lower().strip()
    frame = state_store.get_current_telemetry()
    m = frame.get("metrics", {})
    procs = frame.get("processes", [])
    origin = frame.get("data_origin", "SIMULATION")

    citations: List[str] = [f"Telemetry Frame ({origin}) @ {frame.get('timestamp')}"]

    if "ram" in q or "memory" in q or "leaking" in q:
        top_mem = sorted(procs, key=lambda p: p.get("memory_mb", 0), reverse=True)[:3]
        proc_str = ", ".join(f"{p['name']} (PID {p['pid']}: {p['memory_mb']} MB)" for p in top_mem) or "No process list available"
        answer = (
            f"[{origin}] Memory utilization is {m.get('ram_percent')}% ({m.get('ram_used_gb')} GB used / {m.get('ram_available_gb')} GB available), "
            f"with swap/pagefile at {m.get('swap_percent')}%. Top memory consumers: {proc_str}."
        )
        citations.append(f"Process Snapshot top 3 by memory_mb")
        return {"answer": answer, "data_origin": origin, "citations": citations}

    if "heat" in q or "temp" in q or "overheat" in q or "thermal" in q or "cool" in q:
        temp = m.get("cpu_temp_c")
        if temp is None:
            answer = f"[{origin}] CPU temperature sensor is currently unavailable on this host (returned null). Cannot determine overheating from unexposed hardware sensors."
        else:
            pred = ml_service.predict_thermal(state_store.get_history(origin, 30))
            answer = (
                f"[{origin}] Current CPU package temperature is {temp}°C (Risk: {pred['risk_level']}). "
                f"Predicted trajectory: +30s -> {pred['pred_30s_c']}°C, +60s -> {pred['pred_60s_c']}°C (±{pred['uncertainty_c']}°C). "
                f"Thermal throttling active: {m.get('thermal_throttling')}."
            )
            citations.append(f"Thermal Forecaster ({pred['model_version']})")
        return {"answer": answer, "data_origin": origin, "citations": citations}

    if "security" in q or "virus" in q or "malware" in q or "alert" in q or "threat" in q or "suspicious" in q:
        recent_findings = (
            db.query(SecurityFinding)
            .order_by(SecurityFinding.detected_at.desc())
            .limit(5)
            .all()
        )
        if not recent_findings:
            susp_procs = [p for p in procs if p.get("risk_level") != "LOW RISK"]
            if susp_procs:
                sp = susp_procs[0]
                answer = (
                    f"[{origin}] No persisted scan alerts yet, but live process monitor flags {sp['name']} (PID {sp['pid']}, "
                    f"risk {sp['risk_level']}, anomaly {sp['anomaly_score']}): {sp.get('suspicious_reason', 'Unsigned binary')}."
                )
            else:
                answer = f"[{origin}] Zero security findings recorded in recent scans and no high-risk live processes flagged."
        else:
            lines = [
                f"{f.target_name} [{f.classification}, risk {f.risk_score}]" for f in recent_findings
            ]
            answer = f"Last {len(recent_findings)} security findings from database: " + "; ".join(lines) + "."
            citations.append("DB Table: security_findings (latest 5)")
        return {"answer": answer, "data_origin": origin, "citations": citations}

    if "optimi" in q or "fast" in q or "safest" in q or "clean" in q:
        audit = audit_optimization_opportunities()
        answer = (
            f"[{origin}] Safest optimization actions are 'Clean Safe User Temporary Files' (~{audit['reclaimable_temp_gb']} GB) "
            f"and 'Adaptive Balanced Power Profile' (both VERY LOW risk and reversible). "
            f"Approximately {audit['reclaimable_ram_gb']} GB of standby memory can also be trimmed with approval."
        )
        citations.append("Optimization Audit Engine")
        return {"answer": answer, "data_origin": origin, "citations": citations}

    if "cpu" in q or "spike" in q or "process" in q:
        top_cpu = sorted(procs, key=lambda p: p.get("cpu_percent", 0), reverse=True)[:3]
        proc_str = ", ".join(f"{p['name']} (PID {p['pid']}: {p['cpu_percent']}%)" for p in top_cpu)
        answer = (
            f"[{origin}] CPU load is {m.get('cpu_percent')}% at {m.get('cpu_freq_ghz')} GHz across {m.get('process_count')} processes. "
            f"Highest CPU consumers: {proc_str}."
        )
        citations.append("Live/Simulated Process Table")
        return {"answer": answer, "data_origin": origin, "citations": citations}

    # Default: "Why is my computer slow?" / Explain latest diagnostic report
    diag = ml_service.diagnose(frame)
    top_shap = diag["shap_contributions"][:3]
    shap_str = ", ".join(f"{s['feature']} ({s['impact_percent']}%)" for s in top_shap)
    latest_db = db.query(DiagnosticSession).order_by(DiagnosticSession.created_at.desc()).first()
    if latest_db:
        citations.append(f"DiagnosticSession #{latest_db.id}")
    citations.append(f"XGBoost + TreeSHAP ({diag['model_version']})")

    answer = (
        f"[{origin}] Current AI Health Score is {m.get('health_score')}/100. "
        f"Primary ML diagnosis: {diag['primary_bottleneck'].replace('_', ' ').title()} (confidence {diag['confidence']*100:.1f}%). "
        f"Top TreeSHAP contributing factors: {shap_str}. "
        f"CPU: {m.get('cpu_percent')}%, RAM: {m.get('ram_percent')}%, Disk Latency: {m.get('disk_latency_ms')} ms, Temp: {m.get('cpu_temp_c')}°C."
    )
    return {"answer": answer, "data_origin": origin, "citations": citations}
