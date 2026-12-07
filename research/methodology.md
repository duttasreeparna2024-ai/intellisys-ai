# IntelliSys AI & CausalMind AI — Academic Methodology & Experimental Summary

## 1. Research Problem
Single-metric threshold alerts do not resolve interacting OS bottlenecks (e.g., RAM pressure triggering swap thrashing, which inflates disk queue latency and stalls application responsiveness). IntelliSys AI investigates cross-domain fusion of Resource, Thermal, and Security telemetry paired with Exact TreeSHAP and CausalMind counterfactuals.

## 2. Offline Experimental Results (Verified from `ml/artifacts/training_evaluation_report.json`)
- **Cross-Domain Ablation (XGBoost on 80/20 held-out test split, N=640):**
  - Exp A (Resource Only, 6 features): Accuracy `0.8438`, Macro F1 `0.8408`
  - Exp B (Resource + Thermal, 9 features): Accuracy `0.9625`, Macro F1 `0.9626`
  - Exp C (Resource + Security, 9 features): Accuracy `0.9922`, Macro F1 `0.9922`
  - Exp D (Combined Cross-Domain, 12 features): Accuracy `0.9984`, Macro F1 `0.9984`
- **Thermal Forecasting (Chronological 75/25 split, N_test=584):**
  - +30s Horizon (Ridge / XGBoost): R² `0.9929` / `0.9904`, MAE `1.064°C` / `1.176°C`
  - +60s Horizon (Ridge / XGBoost): R² `0.9767` / `0.9734`, MAE `1.903°C` / `2.031°C`
  - +5m Horizon (XGBoost): R² `0.5381`, RMSE `11.785°C` (disclosed uncertainty reflects unobserved future workload bursts)
- **Self-Supervised Masked Autoencoder:** AUROC `1.0`, F1 `0.9917` (Normal MSE `0.5413` vs Anomaly MSE `10.424`)
- **Federated Learning (FedAvg, 3 Non-IID Clients, 6 Rounds):**
  - Local-Only Client Accuracy on Global Test Set: `0.375`, `0.500`, `0.375`
  - FedAvg Round 6 Global Accuracy: `0.9969` (Communication cost: `2.438 KB/round`)
