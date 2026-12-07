<div align="center">

# 🧠 IntelliSys AI & CausalMind AI

### Autonomous Computer Health Intelligence, Explainable AI Diagnostics, Thermal Anomaly Forecasting, Behavioral Security & Counterfactual Causal Digital Twin

[![Live Website](https://img.shields.io/badge/LIVE_PREVIEW-intellisys--ai.onrender.com-10B981?style=for-the-badge&logo=render&logoColor=white)](https://intellisys-ai.onrender.com)
[![Research](https://img.shields.io/badge/RESEARCH--GRADE-AI%20ENGINEERING-8B5CF6?style=for-the-badge)](#)
[![Domain](https://img.shields.io/badge/PROJECT-INTELLIGENT%20SYSTEMS-06B6D4?style=for-the-badge)](#)
[![Tests](https://img.shields.io/badge/VERIFIED-10_PYTEST_%7C_2_VITEST-10B981?style=for-the-badge)](#-testing--verification)

**From Monitoring Computer Performance to Understanding, Predicting and Simulating System Behaviour.**

[Live Preview](#-live-website-preview) • [Overview](#-overview--problem-solved) • [Demo Gallery](#-live-demo-gallery) • [Architecture](#-system-architecture) • [CausalMind](#-causalmind-ai--mathematical-foundations) • [Results](#-experimental-results) • [Paper & PPT](#-research-paper--presentation) • [Install](#-installation--execution)

</div>

---

## 🌐 Live Website Preview

> ### 🚀 **[Open Live Website Preview → `https://intellisys-ai.onrender.com`](https://intellisys-ai.onrender.com)**
> **Swagger / OpenAPI Docs:** [`https://intellisys-ai.onrender.com/docs`](https://intellisys-ai.onrender.com/docs)

### How Evaluators Can Test the Live Preview in 30 Seconds
1. **Wake-Up Note:** Hosted on Render Free Tier — if the server has been idle, the first load takes ~40–50 seconds to spin up.
2. **Real-Time Mode (`LIVE`):** Starts streaming live container telemetry (`CPU`, `RAM`, `Disk`, `Network`, `Processes`) at **1 Hz** via WebSockets automatically.
3. **Interactive Fault Lab (`SIMULATION DATA`):** Click **`SIMULATION DATA`** in the top navigation bar (or **`Interview Viva Mode`** in the bottom-left sidebar) to inject 10 controlled scenarios (`RAM Memory Leak`, `Thermal Throttling 96°C`, `Disk I/O Thrashing`, `Simulated Cryptominer`) and watch **XGBoost + Exact TreeSHAP**, **Thermal Forecasting**, **Static Security Scanner**, and **CausalMind Counterfactuals** respond in real time!

---

## 👩💻 Author & Technical Profile

**An Individual Self-Developed Research and Engineering Project**

| | | | |
|---|---|---|---|
| **Author** | **SREEPARNA DUTTA** | **Backend** | Python 3.11+, FastAPI, WebSockets |
| **Department** | Computer Science – AI & ML | **Frontend** | React 18, TypeScript, Tailwind CSS |
| **ML Stack** | XGBoost, Scikit-learn, Exact TreeSHAP | **Database** | SQLite, SQLAlchemy (17 Tables) |
| **Deployment** | Docker, Render (`render.yaml`) | **Testing** | Pytest (10/10), Vitest (2/2) |

### 📎 Quick-Open Project Documents & Artifacts
- 📄 **[Click to Open Full Research Paper PDF (6 Pages, Times New Roman)](research/IntelliSys_AI_Project_Paper_Sreeparna_Dutta.pdf)**
- 📊 **[Click to Open 10-Slide Presentation PPT PDF (16:9, Times New Roman)](research/IntelliSys_AI_Presentation_10_Slides_Sreeparna_Dutta.pdf)**
- ⚙️ **[Click to Open Offline ML Training Script (`ml/train_all.py`)](ml/train_all.py)** · 📈 **[Click to Open Evaluation JSON](ml/artifacts/training_evaluation_report.json)**

---

## 🚀 Overview & Problem Solved

Traditional task managers show isolated numbers (`CPU 82%`, `RAM 89%`, `Disk 95%`) without explaining cascading causes (e.g., *high memory usage → pagefile swap → disk latency spike → UI slowdown*) or verifying whether fixes actually work. **IntelliSys AI** and **CausalMind AI** close that gap across seven stages:

> **OBSERVE** (1 Hz OS Telemetry) → **DETECT** (Isolation Forest & Masked AE) → **DIAGNOSE & EXPLAIN** (8-Class XGBoost + Exact TreeSHAP) → **FORECAST** (+30s / +60s / +5m Thermals) → **SIMULATE** (CausalMind `do(X=x)`) → **OPTIMIZE & VERIFY** (Human-Approved Fixes)

### Key Research Contributions
1. **Cross-Domain Fusion:** Combines Resource, Thermal, Process, and Security telemetry with **Exact TreeSHAP** (`pred_contribs=True`).
2. **Multi-Horizon Thermal Forecasting:** Compares Ridge, Random Forest, and XGBoost chronologically at `+30s`, `+60s`, and `+5m` with honest `null` handling when host sensors are unexposed.
3. **CausalMind Digital Twin:** 9-node temporal causal graph + 200-draw Monte Carlo `P(Health | do(X=x))` counterfactuals + safe optimizer validation lab.
4. **Zero-Execution Static Security:** `SHA-256`, Shannon entropy, `pefile` PE inspection, and byte rules—strictly separating static PE schemas from memory features—plus a reversible Quarantine Vault.
5. **Drift & Federated Simulation:** Population Stability Index (`PSI`), Kolmogorov–Smirnov (`KS`) tests, and 3-client non-IID `FedAvg` benchmarks.

---

## 🖥️ Live Demo Gallery

### Flagship Intelligence Dashboards
| 01. Command Center — 1 Hz Live OS Telemetry | 02. CausalMind AI — Counterfactual Digital Twin |
| :---: | :---: |
| [![Command Center](research/screenshots/01_command_center.png)](research/screenshots/01_command_center.png) | [![CausalMind AI](research/screenshots/02_causalmind_twin.png)](research/screenshots/02_causalmind_twin.png) |

### Additional Live Modules *(Click any image to view full size)*
| Thermal Intelligence | Process & Hardware Inspector | ML Research Lab (Confusion Matrix) |
| :---: | :---: | :---: |
| [![Thermal](research/screenshots/04_thermal.png)](research/screenshots/04_thermal.png) | [![Process](research/screenshots/05_process_inspector.png)](research/screenshots/05_process_inspector.png) | [![Research](research/screenshots/03_ml_research.png)](research/screenshots/03_ml_research.png) |

---

## 🏗️ System Architecture

```text
USER OS (Windows / Linux) ──► Built-in 1 Hz Collector / Local Agent (psutil + WMI, localhost-only)
                                       │  REST / X-Agent-Token
                                       ▼
FASTAPI BACKEND ──► SQLAlchemy (17 Normalized Tables) + ReportLab PDF + NL Investigator
      ├──► 8-Class XGBoost + Isolation Forest + Masked AE + Exact TreeSHAP
      ├──► Thermal Regressors (+30s / +60s / +5m) + PSI/KS Drift Monitor
      ├──► Static PE & Shannon Entropy Scanner + Reversible Quarantine Vault
      └──► CausalMind AI (9-Node Temporal Graph + Monte Carlo do(X=x) + Safe Optimizer)
                                       │  1 Hz WebSocket (/ws/telemetry)
                                       ▼
REACT 18 + TYPESCRIPT + TAILWIND + RECHARTS DASHBOARD (Single-Origin Port 8000)
```

---

## 🧠 CausalMind AI & Mathematical Foundations

- **Weighted Health Indicator (0–100):** CPU `20%` + Memory `20%` + Storage/Latency `15%` + Thermal `20%` + Process Anomaly `10%` + Security `15%` (unexposed sensors return `null` with a neutral uncertainty penalty).
- **9-Node Temporal Causal Graph:** `Process Load`, `CPU %`, `RAM %`, `Swap %`, `Disk Latency`, `CPU Temp`, `CPU Freq Ratio`, `Net Anomaly`, `Responsiveness Loss` — edges tagged as `OBSERVED_CORRELATION`, `TEMPORAL_DEPENDENCY`, `CAUSAL_HYPOTHESIS`, or `EXPERIMENTALLY_VALIDATED`.
- **Counterfactual Engine (`P(Health | do(X = x))`):** Evaluates hypothetical fixes with 200 Monte Carlo Structural Causal Model draws ($X_i = f_i(PA_i, U_i)$) and 5th–95th percentile intervals, then validates predicted vs. actual deltas after user approval.

| Metric / Method | Mathematical Formulation |
|---|---|
| **Shannon Entropy** | $H(X) = -\sum_{i=1}^{n} p(x_i)\log_2 p(x_i), \quad 0 \le H(X) \le 8$ |
| **Autoencoder MSE** | $\text{MSE} = \frac{1}{n}\sum_{i=1}^{n}(x_i - \hat{x}_i)^2$ |
| **Shapley Attribution** | $\phi_i = \sum_{S \subseteq F \setminus \{i\}} \frac{\|S\|!(\|F\|-\|S\|-1)!}{\|F\|!}[f(S\cup\{i\})-f(S)]$ |
| **Population Stability Index** | $\text{PSI} = \sum_i (P_i - Q_i)\ln\left(\frac{P_i}{Q_i}\right)$ |

---

## 📊 Experimental Results

All offline metrics are recorded in [`ml/artifacts/training_evaluation_report.json`](ml/artifacts/training_evaluation_report.json) (`seed = 42`, leakage-free splits):

### Cross-Domain Ablation Study (XGBoost, Stratified Held-Out Test, N = 640)
| Experiment | Features | Accuracy | Precision | Recall | Macro F1 |
|---|---:|---:|---:|---:|---:|
| Resource Telemetry Only | 6 | 84.38% | 84.08% | 84.38% | 84.08% |
| Resource + Thermal | 9 | 96.25% | 96.32% | 96.25% | 96.26% |
| Resource + Security | 9 | 99.22% | 99.22% | 99.22% | 99.22% |
| **Combined Cross-Domain** | **12** | **99.84%** | **99.85%** | **99.84%** | **99.84%** |

### Model, Thermal & Federated Benchmarks
- **8-Class Bottleneck (`N=640`):** XGBoost `100.00%` acc (`0.013 ms`), Random Forest `100.00%` (`0.1403 ms`).
- **Static PE Malware (`N=440` test):** Random Forest `100.00%` (`PR-AUC 1.0`), XGBoost `99.77%` (`PR-AUC 1.0`).
- **Thermal Forecasting (`N_test=584` chronological):** `+30s` Ridge `R² = 0.9929` | `+60s` Ridge `R² = 0.9767` | `+5m` XGBoost `R² = 0.5381` (`RMSE 11.785°C`).
- **Masked Autoencoder:** `AUROC = 1.0000`, `F1 = 0.9917` (Normal MSE `0.5413` vs Anomaly MSE `10.4240`).
- **Non-IID Federated Learning (`FedAvg`, 3 Clients, 6 Rounds):** Local-only `37.50%–50.00%` → **FedAvg Round 6 `99.69%`** (`2.438 KB/round`).

---

## 🗄️ Database & Key API Endpoints

- **17 SQLAlchemy Tables** ([`backend/app/database/models.py`](backend/app/database/models.py)): `users`, `agents`, `agent_sessions`, `system_snapshots`, `process_snapshots`, `diagnostic_sessions`, `diagnostic_findings`, `thermal_predictions`, `security_scans`, `security_findings`, `quarantine_items`, `optimization_sessions`, `optimization_actions`, `model_registry`, `model_evaluations`, `audit_logs`, `causal_experiments`.
- **Core Routes** (`http://127.0.0.1:8000/docs`): `WS /ws/telemetry`, `GET /api/system/overview`, `POST /api/diagnostics/run`, `POST /api/thermal/predict`, `GET /api/causal/graph`, `POST /api/causal/counterfactual`, `POST /api/causal/validate`, `POST /api/security/scan`, `POST /api/security/upload-analyze`, `POST /api/optimization/execute`, `GET /api/reports/{report_type}?format=pdf|json`.

---

## 📚 Research Paper & Presentation

| Deliverable | Direct Click-to-Open Link | Highlights |
|---|---|---|
| **Full Project Research Paper (6 Pages, Times New Roman)** | **[Open Research Paper PDF](research/IntelliSys_AI_Project_Paper_Sreeparna_Dutta.pdf)** | Abstract, Literature Gap Matrix, Math Formulations, Live Screenshots, Tables I–III, Ablation & FedAvg Plots, `[1]–[5]` References |
| **10-Slide Presentation Deck (16:9, Times New Roman)** | **[Open 10-Slide PPT PDF](research/IntelliSys_AI_Presentation_10_Slides_Sreeparna_Dutta.pdf)** | Title, Problem, Literature Gap, Architecture, Live Demo Screens, XAI/Thermal, Security, CausalMind, Results, Verification & Viva |

---

## ⚙️ Installation & Execution

```powershell
# Option 1: Windows PowerShell (One Command — Auto Setup & Live 1 Hz Mode)
git clone https://github.com/duttasreeparna2024-ai/intellisys-ai.git
cd intellisys-ai
.\start_dev.ps1
```
```bash
# Option 2: Linux / macOS                         # Option 3: Docker
bash start_dev.sh                                  docker compose up --build
```
Open **`http://127.0.0.1:8000/`** (Swagger Docs: **`http://127.0.0.1:8000/docs`**).  
*(Optional standalone agent: `cd local-agent && pip install -r requirements.txt && python agent.py` | Cloud deploy: [`render.yaml`](render.yaml) + [`Dockerfile`](Dockerfile)).*

---

## 🧪 Testing & Verification

```bash
pytest -v tests/test_intellisys_suite.py    # 10 passed (Backend, ML, Security, CausalMind, Agent)
cd frontend && npm test && npm run build    # 2 passed (Vitest Zod schemas) + Clean Vite dist/
```

**Disclosed Limitations:** (1) `+5m` thermal forecasts carry higher uncertainty (`RMSE 11.785°C`) due to unobserved future bursts; (2) some Windows/VM hosts require OEM drivers for thermal sensors (`null` returned honestly); (3) offline benchmarks use physics-coupled synthetic data; (4) baseline `FedAvg` omits formal differential privacy noise.

---

## 📁 Repository Structure & Citation

```text
intellisys-ai/
├── backend/       # FastAPI, 17 SQLAlchemy models, 1Hz live collector, ML/Causal/Security/PDF services
├── frontend/      # React 18 + TypeScript + Tailwind CSS + Recharts (src/, configs)
├── local-agent/   # Standalone localhost-only Python telemetry & security agent
├── ml/            # train_all.py, CSV datasets (ml/datasets/), trained .joblib models (ml/artifacts/)
├── research/      # Sreeparna Dutta Paper PDF, 10-Slide PPT PDF, 5 live screenshots & BibTeX
├── docs/          # Architecture, DB design, installation & Viva Q&A guides
├── tests/         # Pytest integration & security suite
└── render.yaml, Dockerfile, docker-compose.yml, start_dev.ps1, start_dev.sh
```

```bibtex
@misc{dutta2026intellisys,
  author       = {Sreeparna Dutta},
  title        = {IntelliSys AI and CausalMind AI: Explainable Computer Health Diagnosis, Thermal Forecasting, Behavioral Security and Counterfactual Digital Twin},
  year         = {2026},
  howpublished = {Department of Computer Science (AI \& ML), GitHub Research & Engineering Project},
  url          = {https://github.com/duttasreeparna2024-ai/intellisys-ai}
}
```

<p align="center"><b>INTELLISYS AI × CAUSALMIND AI</b> — <i>Observe Beyond Metrics. Understand Beyond Symptoms. Predict Beyond Monitoring.</i></p>
