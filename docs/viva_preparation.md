# B.Tech CSE Capstone Viva Preparation

1. **Why a Hybrid Local Agent + Web Architecture?**
   Browsers run inside a security sandbox and cannot inspect kernel processes, thermal ACPI zones, or filesystem entropy. `local-agent/agent.py` bridges this via `psutil` and read-only OS APIs over authenticated localhost HTTP.
2. **How are LIVE and SIMULATION modes separated?**
   Every telemetry frame, diagnostic session, thermal prediction, and PDF report explicitly carries `data_origin` (`LIVE` or `SIMULATION`). Unavailable hardware sensors return `null` rather than fabricating readings.
3. **How does TreeSHAP work in IntelliSys AI?**
   `ml_service.py` calls XGBoost's exact TreeSHAP engine (`pred_contribs=True` on `xgb.DMatrix`) for the predicted bottleneck class, producing additive feature attributions grounded in Shapley game theory.
4. **What makes CausalMind AI different from standard monitoring?**
   Standard monitoring triggers threshold alerts on correlated metrics. CausalMind AI models lagged temporal dependencies and structural causal pathways, estimates counterfactual `do(X=x)` interventions with Monte Carlo 90% intervals, and validates predicted vs actual deltas after user-approved execution.
5. **How is safety enforced on security and optimization actions?**
   Uploaded files are never executed; path traversal is blocked via `sanitize_filename`; protected OS processes (`System`, `svchost.exe`, `lsass.exe`, etc.) cannot be terminated; and every quarantine, restore, purge, or optimization requires explicit user confirmation and audit logging.
