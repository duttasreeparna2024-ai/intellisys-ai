from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.core.security import utc_now
from backend.app.database.session import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    role: Mapped[str] = mapped_column(String(32), default="researcher", nullable=False)
    password_hash: Mapped[str] = mapped_column(String(256), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    audit_logs: Mapped[list["AuditLog"]] = relationship(back_populates="user")


class Agent(Base):
    __tablename__ = "agents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    agent_uid: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    hostname: Mapped[str] = mapped_column(String(128), nullable=False)
    os_name: Mapped[str] = mapped_column(String(64), nullable=False)
    os_version: Mapped[str] = mapped_column(String(128), nullable=False)
    architecture: Mapped[str] = mapped_column(String(32), nullable=False)
    cpu_model: Mapped[str] = mapped_column(String(160), nullable=False)
    cpu_cores: Mapped[int] = mapped_column(Integer, nullable=False)
    total_ram_gb: Mapped[float] = mapped_column(Float, nullable=False)
    token_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="paired", nullable=False)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    sessions: Mapped[list["AgentSession"]] = relationship(back_populates="agent", cascade="all, delete-orphan")


class AgentSession(Base):
    __tablename__ = "agent_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    agent_id: Mapped[int] = mapped_column(ForeignKey("agents.id", ondelete="CASCADE"), nullable=False, index=True)
    mode: Mapped[str] = mapped_column(String(24), default="LIVE", nullable=False)
    connected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    disconnected_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    client_ip: Mapped[str] = mapped_column(String(64), default="127.0.0.1", nullable=False)

    agent: Mapped["Agent"] = relationship(back_populates="sessions")


class SystemSnapshot(Base):
    __tablename__ = "system_snapshots"
    __table_args__ = (
        Index("ix_system_snapshots_mode_ts", "data_origin", "recorded_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    agent_id: Mapped[Optional[int]] = mapped_column(ForeignKey("agents.id", ondelete="SET NULL"), nullable=True)
    data_origin: Mapped[str] = mapped_column(String(16), nullable=False, default="SIMULATION")  # LIVE | SIMULATION
    scenario_name: Mapped[str] = mapped_column(String(64), nullable=False, default="normal_workload")
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)

    cpu_percent: Mapped[float] = mapped_column(Float, nullable=False)
    cpu_freq_ghz: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    ram_percent: Mapped[float] = mapped_column(Float, nullable=False)
    ram_used_gb: Mapped[float] = mapped_column(Float, nullable=False)
    ram_available_gb: Mapped[float] = mapped_column(Float, nullable=False)
    swap_percent: Mapped[float] = mapped_column(Float, nullable=False)
    disk_percent: Mapped[float] = mapped_column(Float, nullable=False)
    disk_read_mbps: Mapped[float] = mapped_column(Float, nullable=False)
    disk_write_mbps: Mapped[float] = mapped_column(Float, nullable=False)
    disk_latency_ms: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    cpu_temp_c: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    gpu_temp_c: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    gpu_percent: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    fan_rpm: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    net_down_mbps: Mapped[float] = mapped_column(Float, nullable=False)
    net_up_mbps: Mapped[float] = mapped_column(Float, nullable=False)
    process_count: Mapped[int] = mapped_column(Integer, nullable=False)
    health_score: Mapped[float] = mapped_column(Float, nullable=False)
    sensor_availability: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    raw_payload: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    processes: Mapped[list["ProcessSnapshot"]] = relationship(
        back_populates="snapshot", cascade="all, delete-orphan"
    )


class ProcessSnapshot(Base):
    __tablename__ = "process_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    snapshot_id: Mapped[int] = mapped_column(
        ForeignKey("system_snapshots.id", ondelete="CASCADE"), nullable=False, index=True
    )
    pid: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    ppid: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    exe_path: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    cpu_percent: Mapped[float] = mapped_column(Float, nullable=False)
    memory_mb: Mapped[float] = mapped_column(Float, nullable=False)
    memory_percent: Mapped[float] = mapped_column(Float, nullable=False)
    disk_io_mbps: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    signature_status: Mapped[str] = mapped_column(String(32), default="UNKNOWN", nullable=False)
    anomaly_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    risk_level: Mapped[str] = mapped_column(String(24), default="LOW RISK", nullable=False)

    snapshot: Mapped["SystemSnapshot"] = relationship(back_populates="processes")


class DiagnosticSession(Base):
    __tablename__ = "diagnostic_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    data_origin: Mapped[str] = mapped_column(String(16), nullable=False)
    scenario_name: Mapped[str] = mapped_column(String(64), nullable=False)
    primary_bottleneck: Mapped[str] = mapped_column(String(96), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    anomaly_score: Mapped[float] = mapped_column(Float, nullable=False)
    is_anomaly: Mapped[bool] = mapped_column(Boolean, nullable=False)
    model_version: Mapped[str] = mapped_column(String(64), nullable=False)
    summary_text: Mapped[str] = mapped_column(Text, nullable=False)
    shap_contributions: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    evidence_snapshot: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    limitations: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)

    findings: Mapped[list["DiagnosticFinding"]] = relationship(
        back_populates="session", cascade="all, delete-orphan"
    )


class DiagnosticFinding(Base):
    __tablename__ = "diagnostic_findings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("diagnostic_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    rank: Mapped[int] = mapped_column(Integer, nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    severity: Mapped[str] = mapped_column(String(24), nullable=False)
    probability: Mapped[float] = mapped_column(Float, nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    evidence: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    why_it_matters: Mapped[str] = mapped_column(Text, nullable=False)
    recommended_action: Mapped[str] = mapped_column(Text, nullable=False)
    reasoning_type: Mapped[str] = mapped_column(String(32), default="ML_PREDICTION", nullable=False)

    session: Mapped["DiagnosticSession"] = relationship(back_populates="findings")


class ThermalPrediction(Base):
    __tablename__ = "thermal_predictions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    data_origin: Mapped[str] = mapped_column(String(16), nullable=False)
    model_name: Mapped[str] = mapped_column(String(64), nullable=False)
    model_version: Mapped[str] = mapped_column(String(64), nullable=False)
    current_temp_c: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    pred_30s_c: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    pred_60s_c: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    pred_5m_c: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    uncertainty_c: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    risk_level: Mapped[str] = mapped_column(String(24), nullable=False)
    is_thermal_anomaly: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    sensor_status: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)


class SecurityScan(Base):
    __tablename__ = "security_scans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    data_origin: Mapped[str] = mapped_column(String(16), nullable=False)
    scan_mode: Mapped[str] = mapped_column(String(32), nullable=False)  # quick | directory | deep | upload
    target_path: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False)
    items_scanned: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    items_skipped: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    permission_denied_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    findings_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    duration_seconds: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    scope_report: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    findings: Mapped[list["SecurityFinding"]] = relationship(
        back_populates="scan", cascade="all, delete-orphan"
    )


class SecurityFinding(Base):
    __tablename__ = "security_findings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    scan_id: Mapped[int] = mapped_column(
        ForeignKey("security_scans.id", ondelete="CASCADE"), nullable=False, index=True
    )
    target_name: Mapped[str] = mapped_column(String(160), nullable=False)
    target_path: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    pid: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    sha256: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    shannon_entropy: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    classification: Mapped[str] = mapped_column(String(32), nullable=False)  # LOW RISK | SUSPICIOUS | HIGH RISK | CONFIRMED SIGNATURE MATCH
    detection_category: Mapped[str] = mapped_column(String(64), nullable=False)
    risk_score: Mapped[float] = mapped_column(Float, nullable=False)
    ml_probability: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    signature_result: Mapped[str] = mapped_column(String(96), nullable=False)
    evidence: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    recommended_action: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="ACTIVE", nullable=False)  # ACTIVE | QUARANTINED | WHITELISTED | RESOLVED
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    scan: Mapped["SecurityScan"] = relationship(back_populates="findings")


class QuarantineItem(Base):
    __tablename__ = "quarantine_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    finding_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("security_findings.id", ondelete="SET NULL"), nullable=True
    )
    data_origin: Mapped[str] = mapped_column(String(16), nullable=False)
    item_name: Mapped[str] = mapped_column(String(160), nullable=False)
    original_path: Mapped[str] = mapped_column(String(512), nullable=False)
    vault_path: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    evidence: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="QUARANTINED", nullable=False)  # QUARANTINED | RESTORED | PURGED
    quarantined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    restored_or_purged_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class OptimizationSession(Base):
    __tablename__ = "optimization_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    data_origin: Mapped[str] = mapped_column(String(16), nullable=False)
    approved_by_user: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    before_metrics: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    after_metrics: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    health_delta: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="COMPLETED", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)

    actions: Mapped[list["OptimizationAction"]] = relationship(
        back_populates="session", cascade="all, delete-orphan"
    )


class OptimizationAction(Base):
    __tablename__ = "optimization_actions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("optimization_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    action_key: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    category: Mapped[str] = mapped_column(String(48), nullable=False)
    risk_level: Mapped[str] = mapped_column(String(24), nullable=False)
    reversible: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    executed: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    result_summary: Mapped[str] = mapped_column(Text, nullable=False)

    session: Mapped["OptimizationSession"] = relationship(back_populates="actions")


class ModelRegistry(Base):
    __tablename__ = "model_registry"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    model_name: Mapped[str] = mapped_column(String(96), nullable=False, index=True)
    model_version: Mapped[str] = mapped_column(String(32), nullable=False)
    task_type: Mapped[str] = mapped_column(String(48), nullable=False)  # bottleneck | thermal | malware_static | anomaly | self_supervised
    dataset_name: Mapped[str] = mapped_column(String(96), nullable=False)
    feature_schema: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    hyperparameters: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    artifact_path: Mapped[str] = mapped_column(String(256), nullable=False)
    inference_time_ms: Mapped[float] = mapped_column(Float, nullable=False)
    is_approved: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    trained_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    evaluations: Mapped[list["ModelEvaluation"]] = relationship(
        back_populates="model", cascade="all, delete-orphan"
    )


class ModelEvaluation(Base):
    __tablename__ = "model_evaluations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    model_id: Mapped[int] = mapped_column(
        ForeignKey("model_registry.id", ondelete="CASCADE"), nullable=False, index=True
    )
    split_name: Mapped[str] = mapped_column(String(32), default="test", nullable=False)
    metrics: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    confusion_matrix: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    class_labels: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    evaluated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    model: Mapped["ModelRegistry"] = relationship(back_populates="evaluations")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    actor: Mapped[str] = mapped_column(String(64), default="local_user", nullable=False)
    action: Mapped[str] = mapped_column(String(96), nullable=False, index=True)
    target: Mapped[str] = mapped_column(String(256), nullable=False)
    data_origin: Mapped[str] = mapped_column(String(16), default="SIMULATION", nullable=False)
    approved: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    details: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)

    user: Mapped[Optional["User"]] = relationship(back_populates="audit_logs")


class CausalExperiment(Base):
    __tablename__ = "causal_experiments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    data_origin: Mapped[str] = mapped_column(String(16), nullable=False)
    scenario_name: Mapped[str] = mapped_column(String(64), nullable=False)
    root_cause_node: Mapped[str] = mapped_column(String(64), nullable=False)
    intervention_name: Mapped[str] = mapped_column(String(96), nullable=False)
    predicted_deltas: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    actual_deltas: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    prediction_error: Mapped[float] = mapped_column(Float, nullable=False)
    uncertainty: Mapped[float] = mapped_column(Float, nullable=False)
    model_version: Mapped[str] = mapped_column(String(64), nullable=False)
    conditions: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
