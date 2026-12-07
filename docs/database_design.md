# Database Schema Design

IntelliSys AI uses SQLAlchemy 2.x with 17 normalized tables (`backend/app/database/models.py`):

1. `users` — Local operator accounts & hashed credentials.
2. `agents` — Paired local OS agents (`agent_uid`, `hostname`, OS & hardware specs).
3. `agent_sessions` — Connection lifecycle tracking (`LIVE` mode).
4. `system_snapshots` — Time-stamped telemetry snapshots tagged with `data_origin` (`LIVE` or `SIMULATION`).
5. `process_snapshots` — Per-snapshot process resource & anomaly readings.
6. `diagnostic_sessions` — Persisted ML + TreeSHAP root-cause diagnosis runs.
7. `diagnostic_findings` — Ranked bottleneck culprits linked to `diagnostic_sessions`.
8. `thermal_predictions` — Multi-horizon (`30s`, `60s`, `5m`) temperature forecasts & uncertainty.
9. `security_scans` — Quick, directory, and deep audit summaries + honest scope reports.
10. `security_findings` — File/process risk detections with SHA-256, entropy, and status.
11. `quarantine_items` — Reversible quarantine vault records with SHA-256 integrity checks.
12. `optimization_sessions` — Before/after measured metrics for approved optimizations.
13. `optimization_actions` — Individual approved actions executed per session.
14. `model_registry` — Versioned ML model artifacts, schemas, and inference latency.
15. `model_evaluations` — Held-out test metrics and confusion matrices.
16. `audit_logs` — Immutable security/action trail.
17. `causal_experiments` — CausalMind predicted vs actual post-intervention deltas & prediction error.
