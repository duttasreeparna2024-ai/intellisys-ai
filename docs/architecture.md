# IntelliSys AI & CausalMind AI — System Architecture

```
USER COMPUTER (Windows / Linux)
 ├── Operating System Sensors & Processes (psutil / read-only WMI / /sys/class/thermal)
 └── Local Python Agent (local-agent/agent.py)
       │  Authenticated localhost HTTP (X-Agent-Token)
       ▼
FASTAPI BACKEND (backend/app/main.py)
 ├── Telemetry & Simulation State Store (LIVE vs SIMULATION separation)
 ├── AI Root-Cause Engine (XGBoost + Isolation Forest + Exact TreeSHAP)
 ├── Thermal Forecaster (XGBoost / Random Forest / Ridge for 30s, 60s, 5m)
 ├── Static & Behavioral Security Analyzer (SHA-256, Shannon Entropy, pefile, Quarantine)
 ├── CausalMind AI Engine (Lagged Causal Graph, Monte Carlo do-operator, Safe Optimizer)
 ├── Drift Monitor (PSI & KS-test), NL Investigator, ReportLab PDF Generator
 └── SQLAlchemy Database (17 normalized tables; SQLite default, PostgreSQL compatible)
       │  WebSocket 1Hz (/ws/telemetry) + REST (/api/*)
       ▼
REACT + TYPESCRIPT + TAILWIND DASHBOARD (frontend/)
```
