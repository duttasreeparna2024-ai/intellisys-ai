from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ModeSwitchRequest(BaseModel):
    mode: str = Field(..., pattern="^(LIVE|SIMULATION)$")


class SimulationConfigRequest(BaseModel):
    scenario: str
    intensity: float = Field(default=1.0, ge=0.2, le=2.0)
    duration_seconds: int = Field(default=120, ge=10, le=3600)
    seed: int = Field(default=42, ge=0, le=999999)


class AgentRegisterRequest(BaseModel):
    agent_uid: str
    hostname: str
    os_name: str
    os_version: str
    architecture: str
    cpu_model: str
    cpu_cores: int
    total_ram_gb: float


class TelemetryIngestRequest(BaseModel):
    agent_uid: str
    host_info: Dict[str, Any] = Field(default_factory=dict)
    metrics: Dict[str, Any]
    processes: List[Dict[str, Any]] = Field(default_factory=list)
    sensor_availability: Dict[str, Any] = Field(default_factory=dict)


class DiagnosticRunRequest(BaseModel):
    data_origin: Optional[str] = None


class ThermalPredictRequest(BaseModel):
    model_name: str = Field(default="xgboost", pattern="^(xgboost|random_forest|ridge_temporal)$")


class SecurityScanRequest(BaseModel):
    scan_mode: str = Field(..., pattern="^(quick|directory|deep)$")
    target_path: Optional[str] = None


class QuarantineActionRequest(BaseModel):
    finding_id: Optional[int] = None
    target_name: str
    target_path: str
    sha256: Optional[str] = None
    evidence: List[str] = Field(default_factory=list)
    confirmed: bool = False


class QuarantineManageRequest(BaseModel):
    quarantine_id: int
    confirmed: bool = False


class ProcessActionRequest(BaseModel):
    pid: int
    action: str = Field(..., pattern="^(lower_priority|terminate)$")
    confirmed: bool = False


class OptimizationExecuteRequest(BaseModel):
    action_keys: List[str]
    approved: bool = False


class CounterfactualRequest(BaseModel):
    intervention_key: str
    intensity: float = Field(default=1.0, ge=0.1, le=1.5)


class InterventionValidateRequest(BaseModel):
    intervention_key: str
    approved: bool = False


class NLQueryRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=500)


class SettingsUpdateRequest(BaseModel):
    telemetry_interval_seconds: Optional[float] = Field(default=None, ge=0.5, le=10.0)
    data_retention_days: Optional[int] = Field(default=None, ge=1, le=365)
    scan_exclusions: Optional[List[str]] = None
    preferred_thermal_model: Optional[str] = None
    notifications_enabled: Optional[bool] = None
