<div align="center">
# IntelliSys AI & CausalMind AI
### Autonomous Computer Health Diagnosis, Thermal Anomaly Forecasting, Behavioral Security Analysis & Counterfactual Causal Digital Twin Platform
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-1Hz_WebSockets-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React_18-TypeScript-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![TailwindCSS](https://img.shields.io/badge/Tailwind_CSS-Obsidian_UI-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white)](https://tailwindcss.com/)
[![XGBoost](https://img.shields.io/badge/ML-XGBoost_%2B_TreeSHAP-8B5CF6?style=for-the-badge)](https://xgboost.readthedocs.io/)
[![SQLAlchemy](https://img.shields.io/badge/DB-17_Normalized_Tables-336791?style=for-the-badge)](#database-design--api-endpoints)
[![Tests](https://img.shields.io/badge/Verified-10_Pytest_%7C_2_Vitest-10B981?style=for-the-badge)](#automated-testing--verification)
**Individual Self-Done Research & Engineering Project**  
**Author:** **SREEPARNA DUTTA** · *Department of Computer Science (AI & ML)*
[Live Showcase](#-live-website-demo-gallery) · [Core Concepts & Math](#-core-concepts--mathematical-formulations) · [PPT & Paper](#-research-paper--10-slide-ppt-deck) · [Architecture & APIs](#-hybrid-architecture-database--apis) · [Benchmarks](#-verified-experimental-results) · [Quick Start](#-quick-start-a-to-z)
---
> **Academic Deliverables:**  
> **[Download Full Project Paper PDF (6 Pages, Times New Roman)](research/IntelliSys_AI_Project_Paper_Sreeparna_Dutta.pdf)** · **[Download 10-Slide PPT PDF (16:9, Times New Roman)](research/IntelliSys_AI_Presentation_10_Slides_Sreeparna_Dutta.pdf)**  
> **Live Cloud Demo:** Deploy in 1 click using [`render.yaml`](render.yaml) & [`Dockerfile`](Dockerfile) and paste your `https://...` URL here.
</div>
---
## Table of Contents
1. [Problem Statement & Solution Lifecycle](#problem-statement--solution-lifecycle)
2. [Live Website Demo Gallery (All 10 Modules)](#live-website-demo-gallery)
3. [Core Concepts & Mathematical Formulations](#core-concepts--mathematical-formulations)
4. [Research Paper & 10-Slide PPT Deck (A-to-Z Guide)](#research-paper--10-slide-ppt-deck)
5. [Hybrid Architecture, Database & APIs](#hybrid-architecture-database--apis)
6. [Verified Experimental Results](#verified-experimental-results)
7. [Quick Start (A-to-Z), Docker & Cloud Hosting](#quick-start-a-to-z)
8. [Automated Testing, Viva Q&A & Limitations](#automated-testing--verification)
---
## Problem Statement & Solution Lifecycle
Standard task managers and PC utilities report isolated utilization numbers (`CPU 82%`, `RAM 89%`) without explaining **why** a computer is slow, **how** subsystems trigger cascading bottlenecks (e.g., RAM pressure → pagefile swap → disk queue latency → UI stall), or **what happens** if a remediation is applied. Meanwhile, browsers cannot inspect OS kernel telemetry directly due to security sandboxes.
**IntelliSys AI** solves this end-to-end across a closed intelligent lifecycle:
```text
OBSERVE (1 Hz Real OS Telemetry / 10-Scenario Twin)
   ──► DETECT (Isolation Forest + Masked Autoencoder + PSI/KS Drift)
      ──► DIAGNOSE & EXPLAIN (8-Class XGBoost + Exact TreeSHAP)
         ──► FORECAST (+30s / +60s / +5m Thermal Regressors + Uncertainty)
            ──► SIMULATE (CausalMind Temporal Graph + Monte Carlo do(X=x))
               ──► REMEDIATE & VERIFY (Human-Approved Safe Actions + Error Tracking)
```
---
## Live Website Demo Gallery
### Flagship Dashboards — Command Center & CausalMind Digital Twin
![Command Center Live Telemetry](research/screenshots/01_command_center.png)
*Figure 1: Live 1 Hz Command Center displaying real host metrics, weighted AI Health Gauge, KPI sparklines, and subsystem status.*
![CausalMind Digital Twin](research/screenshots/02_causalmind_twin.png)
*Figure 2: CausalMind AI — 9-node Multivariate Temporal Causal Graph, Monte Carlo `do(X=x)` Counterfactual Engine, and Safe Multi-Objective Optimizer.*
### All 10 Live Website Modules
| AI Root-Cause Analyzer ("Why Is My PC Slow?") | Thermal Intelligence (Honest Null-Sensor Disclosure) |
| :---: | :---: |
| ![AI Root-Cause Diagnostics](research/screenshots/06_diagnostics_slow.png) | ![Thermal Intelligence](research/screenshots/04_thermal.png) |
| **AI Malware & Static Entropy Scanner** | **Live Process & Hardware Inspector** |
| ![AI Malware Scanner](research/screenshots/07_security_scanner.png) | ![Process Inspector](research/screenshots/05_process_inspector.png) |
| **System Accelerator & Benchmark Arena** | **10-Scenario Fault Simulation & Incident Feed** |
| ![Accelerator and Arena](research/screenshots/08_optimizer_arena.png) | ![Simulation and Incidents](research/screenshots/09_simulation_incidents.png) |
| **ML Research Lab & 8×8 Confusion Matrix** | **Local Agent Setup, Architecture & Viva Q&A** |
| ![ML Research Lab](research/screenshots/03_ml_research.png) | ![Agent Setup and Viva Docs](research/screenshots/10_agent_viva_docs.png) |
---
## Core Concepts & Mathematical Formulations
### 1. Weighted AI System Health Indicator (0–100)
Computes an application-defined diagnostic indicator weighted across six subsystems:
- **CPU Pressure (`20%`)** + **Memory Pressure (`20%`)** + **Storage Pressure & Latency (`15%`)** + **Thermal Condition (`20%`)** + **Process Anomalies (`10%`)** + **Security Findings (`15%`)**.
- **Missing Sensor Honesty:** When the OS does not expose CPU temperature without elevated OEM drivers, the sensor returns `null` and applies a conservative neutral uncertainty penalty (`6/20`) instead of falsely reporting `0` penalty.
### 2. Cross-Domain Bottleneck Classification & Exact TreeSHAP
- **8 Operational Classes:** `normal`, `cpu_bottleneck`, `ram_pressure`, `disk_io_bottleneck`, `thermal_limitation`, `excessive_background`, `suspicious_process`, `multiple_bottlenecks`.
- **Exact Shapley Attributions:** Uses XGBoost's native TreeSHAP (`booster.predict(DMatrix, pred_contribs=True)`) paired with an **Isolation Forest** (trained exclusively on normal telemetry) and a **Self-Supervised Masked Reconstruction Autoencoder** (`12 → 16 → 6 → 16 → 12`).
### 3. Multi-Horizon Thermal Forecasting
- Compares **Ridge Temporal**, **Random Forest**, and **XGBoost** regressors on strict chronological `75% / 25%` splits using rolling lag features (`cpu_temp_c`, `cpu_percent`, `gpu_percent`, `cpu_freq_ratio`, `lag-1`, `lag-3`, `rolling_mean_5`, `slope_5`) to forecast **`+30s`**, **`+60s`**, and **`+5m`** with residual standard deviation uncertainty intervals.
### 4. Zero-Execution Static Malware & Shannon Entropy Analysis
- **Shannon Entropy:** $H(X) = -\sum p(x)\log_2 p(x) \in [0.0, 8.0]$ detects packed/encrypted byte distributions without ever executing uploaded files.
- **Strict Domain Separation:** Static PE classification (`file_size_kb`, `shannon_entropy`, `section_count`, `max_section_entropy`, `import_count`, `suspicious_api_count`, `has_digital_signature`, `writable_exec_sections`, `is_temp_path`) is kept strictly separate from memory-forensic schemas, and high entropy alone is never labeled confirmed malware.
- **Reversible Quarantine Vault:** Computes and verifies `SHA-256` digests before isolating or restoring files.
### 5. CausalMind AI — Counterfactual Causal Digital Twin
- **9-Node Temporal Causal Graph:** Models lagged regression dependencies across `process_load`, `cpu_percent`, `ram_percent`, `swap_percent`, `disk_latency_ms`, `cpu_temp_c`, `cpu_freq_ratio`, `net_anomaly_score`, and `responsiveness_loss`, classifying edges into: `OBSERVED_CORRELATION`, `TEMPORAL_DEPENDENCY`, `CAUSAL_HYPOTHESIS`, and `EXPERIMENTALLY_VALIDATED`.
- **Monte Carlo Counterfactual Engine:** Evaluates `P(Health | do(X = x))` via 200 stochastic SCM draws to output expected deltas with 5%–95% confidence bounds.
- **Constrained Safe Optimizer & Validation Lab:** Ranks interventions by utility, stability, and reversibility, executes only on user approval, and saves predicted-vs-actual `prediction_error` to SQLite.
### 6. Drift Monitoring & Non-IID Federated Learning (`FedAvg`)
- **Drift Detection:** Computes Population Stability Index (`PSI`) and two-sample Kolmogorov–Smirnov (`KS`) tests comparing live telemetry against the training baseline.
- **Federated Simulation:** Evaluates `FedAvg` across 3 heterogeneous non-IID client hardware profiles (`Ultrabook 8GB`, `Workstation 32GB`, `Gaming Laptop`) vs local-only and centralized baselines.
---
## Research Paper & 10-Slide PPT Deck
Both academic documents are authored in **Times New Roman** by **Sreeparna Dutta (Dept. of Computer Science — AI & ML)** with embedded live screenshots and verified experimental charts:
### A. Project Research Paper (6 Pages, IEEE-Style, Times New Roman)
**File:** [`research/IntelliSys_AI_Project_Paper_Sreeparna_Dutta.pdf`](research/IntelliSys_AI_Project_Paper_Sreeparna_Dutta.pdf)
- **Abstract & Index Terms**
- **Section I:** Introduction & Problem Statement
- **Section II & Table I:** Literature Survey (CIC-MalMem-2022, EMBER, Sage, SHAP, FedAvg) & Research Gap Matrix
- **Section III & Figs. 1–2:** Hybrid Client-Agent Architecture, Sensor Honesty & Live Screenshots
- **Section IV & Figs. 3–4:** Mathematical Formulations (Health Score, TreeSHAP, Thermal Regressors, Shannon Entropy, CausalMind `do(X=x)`)
- **Section V, Tables II–III & Figs. 5–7:** Ablation Study, Thermal Horizons, Masked Autoencoder, FedAvg Convergence & Pytest/Vitest Verification
- **Section VI & References `[1]–[5]`:** Disclosed Limitations, Conclusion & Verified Bibliography
### B. 10-Slide Presentation Deck (16:9 Widescreen, Times New Roman)
**File:** [`research/IntelliSys_AI_Presentation_10_Slides_Sreeparna_Dutta.pdf`](research/IntelliSys_AI_Presentation_10_Slides_Sreeparna_Dutta.pdf)
| Slide | Title | Slide | Title |
| :-: | :--- | :-: | :--- |
| **1** | Title & Self-Done Declaration (Sreeparna Dutta) | **6** | Explainable Root-Cause AI & Thermal Intelligence |
| **2** | Problem Statement & Solution Lifecycle | **7** | AI Malware Scanner, Static Analysis & Quarantine |
| **3** | Literature Survey & Research Gap Matrix | **8** | CausalMind AI Counterfactual Digital Twin (Demo) |
| **4** | Hybrid 4-Tier Architecture & Safety Guardrails | **9** | Experimental Results: Ablation, AE & FedAvg |
| **5** | Live Website Demo: Command Center & Processes | **10** | Software Verification, Limitations & Conclusion |
---
## Hybrid Architecture, Database & APIs
### 17 Normalized SQLAlchemy Tables (`backend/app/database/models.py`)
`users` · `agents` · `agent_sessions` · `system_snapshots` · `process_snapshots` · `diagnostic_sessions` · `diagnostic_findings` · `thermal_predictions` · `security_scans` · `security_findings` · `quarantine_items` · `optimization_sessions` · `optimization_actions` · `model_registry` · `model_evaluations` · `audit_logs` · `causal_experiments`
### Key REST & WebSocket Endpoints (`http://127.0.0.1:8000/docs`)
- **Streaming & System:** `WS /ws/telemetry` · `GET /api/health` · `GET /api/system/overview` · `GET /api/system/telemetry` · `GET /api/system/processes` · `POST /api/system/processes/action` · `POST /api/system/mode`
- **AI & CausalMind:** `POST /api/diagnostics/run` · `POST /api/thermal/predict` · `GET /api/causal/graph` · `POST /api/causal/counterfactual` · `POST /api/causal/validate` · `POST /api/investigator/ask`
- **Security & Optimization:** `POST /api/security/scan` · `POST /api/security/upload-analyze` · `POST /api/security/quarantine` · `POST /api/security/restore` · `POST /api/optimization/execute` · `POST /api/benchmark/run`
- **Research & Reports:** `GET /api/models/evaluations` · `GET /api/models/drift` · `GET /api/research/datasets` · `GET /api/reports/{report_type}?format=pdf|json`
---
## Verified Experimental Results
All metrics come directly from [`ml/train_all.py`](ml/train_all.py):
### Cross-Domain Ablation Study (XGBoost, Stratified Held-Out Test N = 640)
| Experiment | Features | Accuracy | Precision | Recall | Macro F1 | FPR |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Exp A**: Resource Telemetry Only | 6 | `0.8438` | `0.8408` | `0.8438` | `0.8408` | `0.0125` |
| **Exp B**: Resource + Thermal | 9 | `0.9625` | `0.9632` | `0.9625` | `0.9626` | `0.0125` |
| **Exp C**: Resource + Security | 9 | `0.9922` | `0.9922` | `0.9922` | `0.9922` | `0.0125` |
| **Exp D**: **Combined Cross-Domain** | **12** | **`0.9984`** | **`0.9985`** | **`0.9984`** | **`0.9984`** | `0.0125` |
### Summary Across All ML Pipelines
- **8-Class Bottleneck Classifier (`N=640`):** XGBoost `100.0%` acc (`0.013 ms/sample`), Random Forest `100.0%` (`0.1403 ms/sample`).
- **Static PE Malware Classifier (`N=440` test):** Random Forest `100.0%` (`PR-AUC 1.0`), XGBoost `99.77%` (`PR-AUC 1.0`).
- **Chronological Thermal Forecasting (`N_test=584`):** `+30s` R² `0.9929` (Ridge MAE `1.064°C`), `+60s` R² `0.9767` (Ridge MAE `1.903°C`), `+5m` R² `0.5381` (XGBoost RMSE `11.785°C`).
- **Self-Supervised Masked Autoencoder:** `AUROC = 1.0000`, `F1 = 0.9917` (Normal MSE `0.5413` vs Anomaly MSE `10.4240`).
- **Non-IID Federated Learning (`FedAvg`, 3 Clients, 6 Rounds):** Local-only baselines `0.3750`–`0.5000` → **FedAvg Round 6 `0.9969`** (`2.438 KB/round`).
---
## Quick Start (A-to-Z)
### Option 1: One-Command Launch (Real-Time Host Telemetry)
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
Open **`http://127.0.0.1:8000/`** (Swagger API Docs at **`http://127.0.0.1:8000/docs`**).
### Option 2: Standalone Local Agent (Optional Remote/Separate Process)
```bash
cd local-agent
pip install -r requirements.txt
python agent.py
```
### Option 3: Docker Container
```bash
docker compose up --build
```
### Option 4: Free Cloud Deployment (Render Blueprint)
1. Push repository to GitHub.
2. On [Render](https://render.com) → **New + → Blueprint** → select `intellisys-ai`.
3. Render automatically reads [`render.yaml`](render.yaml) and [`Dockerfile`](Dockerfile) and deploys the full stack.
---
## Automated Testing & Verification
```bash
# Backend, ML, TreeSHAP, Security, Quarantine, CausalMind & Agent tests
pytest -v tests/test_intellisys_suite.py    # 10 passed
# Frontend Zod schema tests & TypeScript/Vite production build
cd frontend && npm test && npm run build    # 2 passed, clean dist/
```
### Disclosed Limitations
1. **Long-Horizon Thermals (+5m):** Higher uncertainty (`RMSE 11.785°C`) because future user workload bursts are unobserved.
2. **OS Thermal Sensor Access:** Some Windows/VM hosts require OEM or elevated WMI drivers; unexposed sensors return `null` rather than guessing.
3. **Offline Datasets & FedAvg Privacy:** Offline benchmarks are deterministic physics-coupled datasets; baseline `FedAvg` keeps raw telemetry local without adding formal differential privacy noise.
---
## Repository Structure
```text
intellisys-ai/
├── backend/              # FastAPI app, 17 SQLAlchemy tables, 1 Hz live collector, ML/Causal/Security/PDF services
├── frontend/             # Vite + React 18 + TypeScript + Tailwind CSS + Recharts observability UI
├── local-agent/          # Standalone localhost-only Python telemetry & security agent
├── ml/                   # Offline training (train_all.py), CSV datasets & versioned .joblib artifacts
├── research/             # Sreeparna Dutta Paper PDF, 10-Slide PPT PDF, 10 live screenshots & BibTeX
├── docs/                 # Architecture, database design, installation & viva preparation guides
├── tests/                # Automated Pytest integration & security test suite
├── render.yaml           # Render Blueprint deployment config
├── Dockerfile            # Multi-stage Node + Python production container
├── start_dev.ps1         # Windows one-command real-time launcher
└── start_dev.sh          # Linux/macOS one-command real-time launcher
```
---
## Citation
```bibtex
@misc{dutta2026intellisys,
  author       = {Sreeparna Dutta},
  title        = {IntelliSys AI \& CausalMind AI: Cross-Domain Explainable Computer Health Diagnosis, Thermal Forecasting, Behavioral Security Analysis, and Counterfactual Digital Twin Optimization},
  year         = {2026},
  howpublished = {Department of Computer Science (AI \& ML), GitHub Repository},
  url          = {https://github.com/duttasreeparna2024-ai/intellisys-ai}
}
```
