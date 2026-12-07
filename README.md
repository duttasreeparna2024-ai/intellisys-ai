# IntelliSys AI & CausalMind AI

**Real-Time Explainable Computer Health Diagnosis, Thermal Anomaly Forecasting, Behavioral Security Analysis & Counterfactual Causal Digital Twin Platform**

> **Author & Developer:** **Sreeparna Dutta** — Department of Computer Science (AI & ML) *(Individual Self-Done Research & Engineering Project)*  
> **Project Paper PDF:** [IntelliSys_AI_Project_Paper_Sreeparna_Dutta.pdf](research/IntelliSys_AI_Project_Paper_Sreeparna_Dutta.pdf)  
> **10-Slide Presentation PDF:** [IntelliSys_AI_Presentation_10_Slides_Sreeparna_Dutta.pdf](research/IntelliSys_AI_Presentation_10_Slides_Sreeparna_Dutta.pdf)  
> **Live Cloud Demo:** *(Deploy this repo on Render using `render.yaml` / `Dockerfile` and paste your `https://...` URL here)*

---

## Overview & Dual-Mode Architecture

**IntelliSys AI** solves the browser sandbox gap and single-metric monitoring blindness through a **Hybrid Client-Agent Architecture**:

1. **Real-Time Live Mode (`LIVE`)** — Enabled out of the box via an embedded 1 Hz OS telemetry collector (`backend/app/services/live_collector.py`) and optional standalone `local-agent/agent.py`, streaming real CPU, per-core load, RAM/Swap, disk throughput, network speeds, 35+ active processes, and read-only OS thermal probes over WebSockets (`/ws/telemetry`). Unavailable sensors transparently report `null` rather than fabricating readings.
2. **Interactive Simulation & Fault Lab (`SIMULATION`)** — Deterministic physics-coupled fault-injection simulator across **10 controlled scenarios** (thermal throttling, RAM leak, disk thrashing, simulated cryptominer/ransomware, compound bottlenecks) strictly separated from `LIVE` readings.

```text
USER OS (Windows / Linux) ──► Live Collector / Local Agent (psutil + WMI, localhost-only)
                                         │  (1 Hz Telemetry + X-Agent-Token)
                                         ▼
FASTAPI BACKEND ──► SQLAlchemy (17 Normalized Tables) + ReportLab PDF + NL Investigator
      │
      ├──► XGBoost + Isolation Forest + Exact TreeSHAP (pred_contribs=True)
      ├──► Multi-Horizon Thermal Forecaster (+30s, +60s, +5m)
      ├──► Static PE & Shannon Entropy Security Analyzer + Reversible Quarantine Vault
      └──► CausalMind AI (Temporal Causal Graph + Monte Carlo Counterfactuals + Safe Optimizer)
                                         │
                                         ▼  1 Hz WebSocket (/ws/telemetry) + REST (/api/*)
REACT 18 + TYPESCRIPT + TAILWIND + RECHARTS DASHBOARD (Single-Origin Port 8000)
```

---

## All 10 Functional Modules

| # | Module | Key Engineering & AI Capabilities |
| :-: | :--- | :--- |
| 1 | **Command Center** | 1 Hz WebSocket stream, weighted AI Health Gauge, KPI sparklines (`1m`/`5m`/`1h`/`24h`), Natural Language Investigator drawer. |
| 2 | **Why Is My PC Slow?** | 8-class XGBoost + Isolation Forest + Masked Autoencoder + **Exact TreeSHAP** feature attributions + downloadable PDF/JSON reports. |
| 3 | **Thermal Intelligence** | Chronological `+30s`, `+60s`, `+5m` temperature forecasts (Ridge, Random Forest, XGBoost) with uncertainty intervals & null-sensor honesty. |
| 4 | **AI Malware Scanner** | Quick/Directory/Deep audits, zero-execution file upload sandbox (`SHA-256`, Shannon entropy H(X), `pefile` inspection, byte rules) & reversible **Quarantine Vault**. |
| 5 | **Process Inspector** | Live PID/PPID task table, search/sort, XAI risk explanation drawer, priority lowering, and protected OS process locks (`System`, `svchost.exe`, `lsass.exe`). |
| 6 | **Accelerator & Arena** | User-approved optimization checklist, safe temp cleanup, before/after measured verification, and bounded CPU/Memory/Disk micro-benchmarks. |
| 7 | **CausalMind Twin Lab** | 9-node temporal causal graph (Correlation vs Temporal vs Causal vs Validated), Monte Carlo `do(X=x)` counterfactuals, safe multi-objective optimizer & Validation Lab. |
| 8 | **Simulation & Incidents** | 10 deterministic seeded fault scenarios + chronological incident correlation timeline. |
| 9 | **ML Research Lab** | Cross-domain ablation (Exp A–D), confusion matrices, PSI/KS drift monitor, dataset EDA + CSV upload, self-supervised AE & non-IID `FedAvg`. |
| 10 | **Agent, Viva & Presentation** | Downloadable `agent.py`, architecture diagrams, Viva Q&A, privacy controls, and 10-Stage **Interview Board Presentation Mode**. |

---

## Verified Experimental Results (`ml/artifacts/training_evaluation_report.json`)

### Cross-Domain Ablation Study (Stratified Held-Out Test Split, N = 640)
| Experiment | Features | Accuracy | Precision | Recall | Macro F1 |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Exp A**: Resource Telemetry Only | 6 | `0.8438` | `0.8408` | `0.8438` | `0.8408` |
| **Exp B**: Resource + Thermal | 9 | `0.9625` | `0.9632` | `0.9625` | `0.9626` |
| **Exp C**: Resource + Security | 9 | `0.9922` | `0.9922` | `0.9922` | `0.9922` |
| **Exp D**: Combined Cross-Domain | 12 | **`0.9984`** | **`0.9985`** | **`0.9984`** | **`0.9984`** |

### Additional Benchmarks
- **Bottleneck Classifier (`N=640`)**: XGBoost `100.0%` acc (`0.013 ms/sample`), Random Forest `100.0%` (`0.1403 ms/sample`).
- **Static PE Malware Classifier (Domain-Separated)**: Random Forest `100.0%` (`PR-AUC 1.0`), XGBoost `99.77%` (`PR-AUC 1.0`).
- **Thermal Forecasting (Chronological Split, `N_test=584`)**: `+30s` R² = `0.9929` (MAE `1.064°C`), `+60s` R² = `0.9767` (MAE `1.903°C`), `+5m` R² = `0.5381` (XGBoost RMSE `11.785°C`).
- **Self-Supervised Masked Autoencoder**: `AUROC = 1.0000`, `F1 = 0.9917` (Normal MSE `0.5413` vs Anomaly MSE `10.4240`).
- **Non-IID Federated Learning (`FedAvg`, 3 Clients, 6 Rounds)**: Local-only clients `0.3750`–`0.5000` vs **FedAvg Round 6 Global Accuracy `0.9969`** (`2.438 KB/round`).

---

## Quick Start (Runs Real-Time Out of the Box)

### Option 1: One-Command Launch
- **Windows PowerShell:**
  ```powershell
  git clone https://github.com/duttasreeparna2024-ai/intellisys-ai.git
  cd intellisys-ai
  .\start_dev.ps1
  ```
- **Linux / macOS:**
  ```bash
  git clone https://github.com/duttasreeparna2024-ai/intellisys-ai.git
  cd intellisys-ai
  bash start_dev.sh
  ```
Open **`http://127.0.0.1:8000/`** (Swagger API docs at `http://127.0.0.1:8000/docs`).

### Option 2: Docker (Single Container)
```bash
docker compose up --build
```

### Option 3: One-Click Cloud Hosting (Render)
1. Push this repo to GitHub.
2. On [Render](https://render.com) → **New + → Blueprint** → connect this repository.
3. Render reads `render.yaml` and `Dockerfile` automatically and deploys the full React + FastAPI + ML stack.

---

## Automated Testing
```bash
# Backend, ML, Security & Live Collector suite (10 passed)
pytest -v tests/test_intellisys_suite.py

# Frontend schema unit tests (2 passed) & production build
cd frontend && npm test && npm run build
```

---

## Project Structure
```text
intellisys-ai/
├── backend/              # FastAPI app, 17 SQLAlchemy models, live 1Hz OS collector, ML/Causal/Security/PDF services
├── frontend/             # Vite + React 18 + TypeScript + Tailwind CSS + Recharts UI
├── local-agent/          # Standalone localhost-only Python telemetry & security agent
├── ml/                   # Offline training (train_all.py), datasets & versioned .joblib artifacts
├── research/             # Sreeparna Dutta Project Paper PDF, 10-Slide PPT PDF & BibTeX
├── docs/                 # Architecture, database design, installation & viva preparation guides
├── tests/                # Automated Pytest integration & security tests
├── render.yaml           # Free Render Blueprint deployment config
├── Dockerfile            # Multi-stage Node + Python production container
├── start_dev.ps1         # Windows one-command launcher
└── start_dev.sh          # Linux/macOS one-command launcher
```
