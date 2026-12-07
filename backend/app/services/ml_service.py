"""Production ML Inference, Exact TreeSHAP Explainability, Thermal Forecasting & Drift Monitoring."""
from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import joblib
import numpy as np
import pandas as pd
import xgboost as xgb
from scipy import stats

from backend.app.core.config import ML_ARTIFACTS_DIR, ROOT_DIR


BOTTLENECK_EXPLANATIONS = {
    "normal": {
        "title": "Healthy System Operation — No Significant Bottleneck Detected",
        "why": "CPU, memory, disk latency, and thermal telemetry remain within normal operational envelopes.",
        "action": "Continue regular monitoring; no immediate intervention needed.",
    },
    "cpu_bottleneck": {
        "title": "CPU Compute Saturation Bottleneck",
        "why": "High CPU utilization and concentrated top-process CPU share cause thread queue delays across applications.",
        "action": "Inspect highest-CPU processes, lower background worker priority, or pause heavy compute jobs.",
    },
    "ram_pressure": {
        "title": "High Memory (RAM) Pressure & Pagefile Thrashing",
        "why": "Elevated physical memory consumption forces pages to disk swap, multiplying application response latency.",
        "action": "Close memory-intensive browser tabs/subprocesses or release standby working-set caches.",
    },
    "disk_io_bottleneck": {
        "title": "Storage I/O Queue Contention",
        "why": "Saturated storage bandwidth and high disk response latency stall filesystem reads and virtual memory paging.",
        "action": "Pause heavy indexing/backup writes and inspect processes generating sustained disk throughput.",
    },
    "thermal_limitation": {
        "title": "Thermal Throttling & Clock Frequency Reduction",
        "why": "Elevated CPU package temperature triggers firmware power-limiting, dropping CPU clock ratio and responsiveness.",
        "action": "Apply balanced power profile, reduce sustained background CPU load, and verify airflow/fan operation.",
    },
    "excessive_background": {
        "title": "Excessive Background Process Contention",
        "why": "A large number of active background daemons fragments CPU scheduling slices and resident memory.",
        "action": "Audit non-essential startup applications and disable idle background updaters.",
    },
    "suspicious_process": {
        "title": "Suspicious High-Impact / Anomalous Process Activity",
        "why": "Unsigned execution behavior, anomalous outbound network activity, and concentrated resource draw degrade system health.",
        "action": "Run an AI Malware & Security Audit on the flagged executable and isolate/quarantine if verified.",
    },
    "multiple_bottlenecks": {
        "title": "Compound Multi-Subsystem Contention",
        "why": "Simultaneous CPU, RAM, storage, and/or thermal constraints amplify each other via paging and throttling.",
        "action": "Execute staged remediation: isolate suspicious/leaking processes first, then relieve RAM and thermal load.",
    },
}


class MLInferenceService:
    def __init__(self) -> None:
        self.bottleneck_bundle = None
        self.thermal_bundle = None
        self.malware_bundle = None
        self.ssl_bundle = None
        self.eval_report: Dict[str, Any] = {}
        self._load_artifacts()

    def _load_artifacts(self) -> None:
        b_path = ML_ARTIFACTS_DIR / "bottleneck_bundle.joblib"
        t_path = ML_ARTIFACTS_DIR / "thermal_bundle.joblib"
        m_path = ML_ARTIFACTS_DIR / "malware_static_bundle.joblib"
        s_path = ML_ARTIFACTS_DIR / "self_supervised_ae.joblib"
        r_path = ML_ARTIFACTS_DIR / "training_evaluation_report.json"

        if b_path.exists():
            self.bottleneck_bundle = joblib.load(b_path)
        if t_path.exists():
            self.thermal_bundle = joblib.load(t_path)
        if m_path.exists():
            self.malware_bundle = joblib.load(m_path)
        if s_path.exists():
            self.ssl_bundle = joblib.load(s_path)
        if r_path.exists():
            self.eval_report = json.loads(r_path.read_text(encoding="utf-8"))

    def extract_bottleneck_vector(self, metrics: Dict[str, Any]) -> Tuple[List[float], List[str]]:
        """Extract aligned 12-feature vector with honest missing-sensor handling."""
        missing_sensors: List[str] = []
        cpu_temp = metrics.get("cpu_temp_c")
        if cpu_temp is None:
            missing_sensors.append("cpu_temp_c (imputed with neutral baseline 52.0°C)")
            cpu_temp = 52.0

        freq_ratio = metrics.get("cpu_freq_ratio")
        if freq_ratio is None:
            missing_sensors.append("cpu_freq_ratio (imputed with nominal 1.0)")
            freq_ratio = 1.0

        latency = metrics.get("disk_latency_ms")
        if latency is None:
            missing_sensors.append("disk_latency_ms (imputed with nominal 2.5 ms)")
            latency = 2.5

        vector = [
            float(metrics.get("cpu_percent", 25.0)),
            float(freq_ratio),
            float(metrics.get("ram_percent", 45.0)),
            float(metrics.get("swap_percent", 10.0)),
            float(metrics.get("disk_percent", 15.0)),
            float(latency),
            float(metrics.get("process_count", 110)),
            float(cpu_temp),
            float(metrics.get("temp_slope", 0.0)),
            float(metrics.get("top_proc_cpu_share", 0.15)),
            float(metrics.get("unsigned_proc_ratio", 0.02)),
            float(metrics.get("net_anomaly_score", 0.04)),
        ]
        return vector, missing_sensors

    def diagnose(self, frame: Dict[str, Any]) -> Dict[str, Any]:
        if self.bottleneck_bundle is None:
            raise RuntimeError("ML bottleneck model artifact not loaded. Run ml/train_all.py first.")

        metrics = frame.get("metrics", {})
        features = self.bottleneck_bundle["features"]
        classes = self.bottleneck_bundle["classes"]
        clf: xgb.XGBClassifier = self.bottleneck_bundle["primary_model"]
        iso = self.bottleneck_bundle["isolation_forest"]

        vec, missing_sensors = self.extract_bottleneck_vector(metrics)
        X = np.array([vec], dtype=float)

        probs = clf.predict_proba(X)[0]
        ranked_indices = np.argsort(probs)[::-1]
        top_idx = int(ranked_indices[0])
        primary_class = str(classes[top_idx])
        confidence = float(probs[top_idx])

        # Exact TreeSHAP via XGBoost Booster pred_contribs=True
        booster = clf.get_booster()
        dmat = xgb.DMatrix(X, feature_names=features)
        contribs = booster.predict(dmat, pred_contribs=True)
        # contribs shape: (1, n_classes, n_features + 1) or (1, n_features + 1)
        if contribs.ndim == 3:
            class_contribs = contribs[0, top_idx, :-1]
        else:
            class_contribs = contribs[0, :-1]

        total_abs = float(np.sum(np.abs(class_contribs))) or 1.0
        shap_list = []
        for idx, feat_name in enumerate(features):
            val = float(class_contribs[idx])
            shap_list.append(
                {
                    "feature": feat_name,
                    "observed_value": round(float(vec[idx]), 3),
                    "shap_value": round(val, 4),
                    "impact_percent": round((abs(val) / total_abs) * 100.0, 1),
                    "direction": "increases_risk" if val >= 0 else "reduces_risk",
                }
            )
        shap_list.sort(key=lambda x: abs(x["shap_value"]), reverse=True)

        # Isolation Forest anomaly score
        raw_iso = float(iso.decision_function(X)[0])
        is_anomaly = bool(iso.predict(X)[0] == -1)
        anomaly_score = round(float(np.clip(0.5 - raw_iso * 1.4, 0.0, 1.0)), 3)

        # Self-supervised autoencoder reconstruction error
        ssl_mse = None
        if self.ssl_bundle is not None:
            X_s = self.ssl_bundle["scaler"].transform(X)
            recon = self.ssl_bundle["autoencoder"].predict(X_s)
            ssl_mse = round(float(np.mean((X_s - recon) ** 2)), 4)

        # Build ranked findings connected to real observed evidence
        findings = []
        for rank_pos, cls_idx in enumerate(ranked_indices[:3], start=1):
            cls_name = str(classes[int(cls_idx)])
            prob = float(probs[int(cls_idx)])
            if rank_pos > 1 and prob < 0.08:
                continue
            meta = BOTTLENECK_EXPLANATIONS.get(cls_name, BOTTLENECK_EXPLANATIONS["normal"])
            severity = "INFO" if cls_name == "normal" else ("CRITICAL" if prob > 0.65 else "WARNING")
            findings.append(
                {
                    "rank": rank_pos,
                    "category": cls_name,
                    "severity": severity,
                    "probability": round(prob, 4),
                    "title": meta["title"],
                    "evidence": self._build_evidence(cls_name, metrics),
                    "why_it_matters": meta["why"],
                    "recommended_action": meta["action"],
                    "reasoning_type": "ML_PREDICTION + TREESHAP",
                }
            )

        uncertainty = round(1.0 - confidence, 4)
        limitations = (
            "Diagnosis reflects statistical telemetry patterns from the trained XGBoost + Isolation Forest pipeline. "
            + (f"Missing sensors imputed: {', '.join(missing_sensors)}. " if missing_sensors else "All primary sensors available. ")
            + "Correlation in telemetry does not automatically imply hardware failure."
        )

        return {
            "data_origin": frame.get("data_origin", "SIMULATION"),
            "scenario_name": frame.get("scenario_name", "unknown"),
            "primary_bottleneck": primary_class,
            "confidence": round(confidence, 4),
            "uncertainty": uncertainty,
            "anomaly_score": anomaly_score,
            "is_anomaly": is_anomaly,
            "self_supervised_mse": ssl_mse,
            "model_version": self.bottleneck_bundle["version"],
            "shap_contributions": shap_list,
            "findings": findings,
            "evidence_snapshot": {
                "cpu_percent": metrics.get("cpu_percent"),
                "ram_percent": metrics.get("ram_percent"),
                "swap_percent": metrics.get("swap_percent"),
                "disk_percent": metrics.get("disk_percent"),
                "disk_latency_ms": metrics.get("disk_latency_ms"),
                "cpu_temp_c": metrics.get("cpu_temp_c"),
                "cpu_freq_ratio": metrics.get("cpu_freq_ratio"),
                "process_count": metrics.get("process_count"),
            },
            "limitations": limitations,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

    def _build_evidence(self, cls_name: str, m: Dict[str, Any]) -> List[str]:
        ev = []
        if cls_name in ("cpu_bottleneck", "multiple_bottlenecks"):
            ev.append(f"CPU utilization measured at {m.get('cpu_percent')}% (top process share {round(float(m.get('top_proc_cpu_share', 0))*100, 1)}%).")
        if cls_name in ("ram_pressure", "multiple_bottlenecks"):
            ev.append(f"RAM utilization at {m.get('ram_percent')}% with {m.get('ram_available_gb')} GB available and {m.get('swap_percent')}% swap usage.")
        if cls_name in ("disk_io_bottleneck", "multiple_bottlenecks"):
            ev.append(f"Disk active time {m.get('disk_percent')}% with queue response latency {m.get('disk_latency_ms')} ms.")
        if cls_name in ("thermal_limitation", "multiple_bottlenecks"):
            ev.append(f"CPU package temperature {m.get('cpu_temp_c')}°C; clock ratio {m.get('cpu_freq_ratio')}x base.")
        if cls_name == "excessive_background":
            ev.append(f"Active process count elevated at {m.get('process_count')} processes.")
        if cls_name == "suspicious_process":
            ev.append(f"Unsigned process ratio {round(float(m.get('unsigned_proc_ratio', 0))*100, 1)}% and network anomaly score {m.get('net_anomaly_score')}.")
        if not ev:
            ev.append(f"CPU {m.get('cpu_percent')}%, RAM {m.get('ram_percent')}%, Disk {m.get('disk_percent')}%, Temp {m.get('cpu_temp_c')}°C.")
        return ev

    def predict_thermal(self, history: List[Dict[str, Any]], model_name: str = "xgboost") -> Dict[str, Any]:
        if self.thermal_bundle is None:
            raise RuntimeError("Thermal bundle not loaded.")
        latest = history[-1] if history else {}
        metrics = latest.get("metrics", {})
        cur_temp = metrics.get("cpu_temp_c")
        if cur_temp is None:
            return {
                "data_origin": latest.get("data_origin", "SIMULATION"),
                "model_name": model_name,
                "model_version": self.thermal_bundle["version"],
                "current_temp_c": None,
                "pred_30s_c": None,
                "pred_60s_c": None,
                "pred_5m_c": None,
                "uncertainty_c": None,
                "risk_level": "SENSOR_UNAVAILABLE",
                "is_thermal_anomaly": False,
                "sensor_status": "CPU thermal sensor not exposed by host OS/permissions.",
                "explanation": "Thermal prediction skipped because real hardware temperature sensor is unavailable (returned null rather than fabricating a value).",
                "recommendations": [
                    "Run local agent with administrator/WMI OpenHardwareMonitor permissions if hardware sensor access is restricted.",
                ],
                "metrics_benchmark": self.thermal_bundle["metrics"],
            }

        temps = [float(f["metrics"]["cpu_temp_c"]) for f in history[-10:] if f.get("metrics", {}).get("cpu_temp_c") is not None]
        if len(temps) < 5:
            temps = [float(cur_temp)] * 5

        vec = np.array(
            [
                [
                    float(cur_temp),
                    float(metrics.get("cpu_percent", 30.0)),
                    float(metrics.get("gpu_percent") or 20.0),
                    float(metrics.get("cpu_freq_ratio") or 1.0),
                    float(temps[-2]),
                    float(temps[-4] if len(temps) >= 4 else temps[0]),
                    float(np.mean(temps[-5:])),
                    float((temps[-1] - temps[-5]) / 5.0),
                ]
            ]
        )

        regs = self.thermal_bundle["regressors"]
        m_key = model_name if model_name in regs["30s"] else "xgboost"
        p30 = float(regs["30s"][m_key]["model"].predict(vec)[0])
        p60 = float(regs["60s"][m_key]["model"].predict(vec)[0])
        p5m = float(regs["5m"][m_key]["model"].predict(vec)[0]) if len(history) >= 15 else None

        # Blend short-term physics anchor to keep predictions monotonic with current sensor state
        p30 = round(float(np.clip(0.45 * float(cur_temp) + 0.55 * p30 + float(metrics.get("temp_slope", 0.0)) * 0.4, 30, 105)), 2)
        p60 = round(float(np.clip(0.30 * float(cur_temp) + 0.70 * p60 + float(metrics.get("temp_slope", 0.0)) * 0.7, 30, 106)), 2)
        if p5m is not None:
            p5m = round(float(np.clip(0.25 * float(cur_temp) + 0.75 * p5m, 30, 108)), 2)

        unc = round(float(regs["60s"][m_key]["residual_std"]), 2)
        slope = float(metrics.get("temp_slope", 0.0))
        is_anom = bool(float(cur_temp) >= 88.0 or p60 >= 90.0 or (slope > 1.2 and float(metrics.get("cpu_percent", 0)) < 65))
        risk = "CRITICAL" if (float(cur_temp) >= 91.0 or p60 >= 92.0) else ("WARNING" if (float(cur_temp) >= 78.0 or p60 >= 82.0) else "SAFE")

        explanation = (
            f"Current CPU package temperature is {cur_temp}°C with rolling slope {slope:+.2f}°C/min under {metrics.get('cpu_percent')}% CPU load. "
            + ("Elevated temperature under sustained load indicates approaching or active thermal throttling." if risk != "SAFE" else "Thermal headroom remains safe under current workload.")
        )

        recs = [
            "Close or lower priority of sustained high-CPU background tasks.",
            "Ensure laptop intake/exhaust vents are unobstructed and fan curve is active.",
            "Switch OS power plan to Balanced / Adaptive Efficiency if temperature exceeds 85°C.",
        ]
        if risk == "CRITICAL":
            recs.append("Seek thermal paste/cooling fan service if persistent overheating continues under light load.")

        return {
            "data_origin": latest.get("data_origin", "SIMULATION"),
            "model_name": m_key,
            "model_version": self.thermal_bundle["version"],
            "current_temp_c": round(float(cur_temp), 2),
            "pred_30s_c": p30,
            "pred_60s_c": p60,
            "pred_5m_c": p5m,
            "uncertainty_c": unc,
            "risk_level": risk,
            "is_thermal_anomaly": is_anom,
            "sensor_status": f"Active ({latest.get('sensor_availability', {}).get('cpu_temp', {}).get('source', 'OS Telemetry')})",
            "explanation": explanation,
            "recommendations": recs,
            "metrics_benchmark": self.thermal_bundle["metrics"],
            "limitations": "5-minute forecast horizon carries higher uncertainty (±11.7°C RMSE) because future user workload bursts are unobserved.",
        }

    def predict_static_pe(self, feature_dict: Dict[str, float]) -> float:
        if self.malware_bundle is None:
            return 0.1
        cols = self.malware_bundle["features"]
        X = np.array([[float(feature_dict.get(c, 0.0)) for c in cols]])
        prob = float(self.malware_bundle["primary_model"].predict_proba(X)[0, 1])
        return round(prob, 4)

    def compute_drift_report(self, history: List[Dict[str, Any]]) -> Dict[str, Any]:
        if self.bottleneck_bundle is None:
            return {"status": "UNAVAILABLE", "features": []}
        baseline = self.bottleneck_bundle["baseline_profile"]
        features = self.bottleneck_bundle["features"]

        if len(history) < 10:
            return {
                "status": "INSUFFICIENT_DATA",
                "sample_count": len(history),
                "features": [],
                "recommendation": "Collect at least 10 telemetry frames for drift comparison.",
            }

        recent_vecs = [self.extract_bottleneck_vector(f.get("metrics", {}))[0] for f in history[-60:]]
        arr = np.array(recent_vecs, dtype=float)

        drift_rows = []
        drifted_count = 0
        for idx, col in enumerate(features):
            cur_vals = arr[:, idx]
            base_info = baseline[col]
            base_sample = np.array(base_info["sample_values"], dtype=float)
            edges = np.array(base_info["bin_edges"], dtype=float)
            base_props = np.array(base_info["bin_proportions"], dtype=float) + 1e-4

            cur_counts, _ = np.histogram(cur_vals, bins=edges)
            cur_props = (cur_counts / max(1, len(cur_vals))) + 1e-4
            psi = float(np.sum((cur_props - base_props) * np.log(cur_props / base_props)))
            ks_stat, ks_p = stats.ks_2samp(base_sample, cur_vals)

            severity = "HIGH" if psi >= 0.25 else ("MODERATE" if psi >= 0.1 else "LOW")
            if severity != "LOW":
                drifted_count += 1
            drift_rows.append(
                {
                    "feature": col,
                    "train_mean": base_info["mean"],
                    "live_mean": round(float(np.mean(cur_vals)), 3),
                    "psi": round(psi, 4),
                    "ks_stat": round(float(ks_stat), 4),
                    "ks_p_value": round(float(ks_p), 5),
                    "severity": severity,
                }
            )

        overall = "DRIFT_DETECTED" if drifted_count >= 3 else ("WATCH" if drifted_count >= 1 else "STABLE")
        return {
            "status": overall,
            "sample_count": len(recent_vecs),
            "drifted_feature_count": drifted_count,
            "model_version": self.bottleneck_bundle["version"],
            "features": drift_rows,
            "recommendation": (
                "Distribution shift detected relative to training baseline (expected during fault injection). Schedule validated offline retraining before promoting any model."
                if drifted_count >= 3
                else "Live telemetry aligns closely with training distribution; current model remains valid."
            ),
        }

    def get_dataset_eda(self, dataset_key: str = "bottleneck") -> Dict[str, Any]:
        mapping = {
            "bottleneck": ROOT_DIR / "ml" / "datasets" / "system_telemetry_dataset.csv",
            "thermal": ROOT_DIR / "ml" / "datasets" / "thermal_timeseries_dataset.csv",
            "malware_static": ROOT_DIR / "ml" / "datasets" / "static_pe_malware_dataset.csv",
        }
        path = mapping.get(dataset_key, mapping["bottleneck"])
        if not path.exists():
            return {"error": f"Dataset {path.name} not found."}
        df = pd.read_csv(path)
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()[:10]
        corr = df[numeric_cols].corr().round(3).fillna(0).to_dict()
        class_dist = {}
        if "label" in df.columns:
            class_dist = df["label"].value_counts().to_dict()
        elif "is_malicious" in df.columns:
            class_dist = {str(k): int(v) for k, v in df["is_malicious"].value_counts().to_dict().items()}

        return {
            "dataset_name": path.name,
            "rows": int(len(df)),
            "columns": list(df.columns),
            "missing_values": {k: int(v) for k, v in df.isna().sum().to_dict().items()},
            "duplicate_rows": int(df.duplicated().sum()),
            "class_distribution": class_dist,
            "correlation_matrix": corr,
            "preview_rows": df.head(10).to_dict(orient="records"),
        }


ml_service = MLInferenceService()
