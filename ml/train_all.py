"""Offline ML training, evaluation, ablation, self-supervised, and federated learning pipeline.

Generates deterministic, leakage-free datasets, trains versioned models, evaluates on
held-out test splits, and persists artifacts + evaluation JSON into ml/artifacts/.
"""
from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

import joblib
import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.ensemble import IsolationForest, RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    precision_score,
    r2_score,
    recall_score,
    roc_auc_score,
    root_mean_squared_error,
)
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier

ROOT_DIR = Path(__file__).resolve().parents[1]
DATASETS_DIR = ROOT_DIR / "ml" / "datasets"
ARTIFACTS_DIR = ROOT_DIR / "ml" / "artifacts"
DATASETS_DIR.mkdir(parents=True, exist_ok=True)
ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)

SEED = 42

BOTTLENECK_FEATURES = [
    "cpu_percent",
    "cpu_freq_ratio",
    "ram_percent",
    "swap_percent",
    "disk_percent",
    "disk_latency_ms",
    "process_count",
    "cpu_temp_c",
    "temp_slope",
    "top_proc_cpu_share",
    "unsigned_proc_ratio",
    "net_anomaly_score",
]

BOTTLENECK_CLASSES = [
    "normal",
    "cpu_bottleneck",
    "ram_pressure",
    "disk_io_bottleneck",
    "thermal_limitation",
    "excessive_background",
    "suspicious_process",
    "multiple_bottlenecks",
]

STATIC_PE_FEATURES = [
    "file_size_kb",
    "shannon_entropy",
    "section_count",
    "max_section_entropy",
    "import_count",
    "suspicious_api_count",
    "has_digital_signature",
    "writable_exec_sections",
    "is_temp_path",
]

THERMAL_FEATURES = [
    "cpu_temp_c",
    "cpu_percent",
    "gpu_percent",
    "cpu_freq_ratio",
    "temp_lag_1",
    "temp_lag_3",
    "temp_rolling_mean_5",
    "temp_slope_5",
]


def _generate_bottleneck_dataset(n_samples: int = 3200, seed: int = SEED) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows: List[Dict[str, Any]] = []
    per_class = n_samples // len(BOTTLENECK_CLASSES)

    for label in BOTTLENECK_CLASSES:
        for _ in range(per_class):
            cpu = rng.uniform(12, 42)
            freq_ratio = rng.uniform(0.90, 1.15)
            ram = rng.uniform(28, 56)
            swap = rng.uniform(2, 16)
            disk = rng.uniform(5, 25)
            latency = rng.uniform(0.8, 4.5)
            procs = rng.integers(85, 145)
            temp = 42.0 + 0.28 * cpu + rng.normal(0, 2.5)
            temp_slope = rng.normal(0.0, 0.2)
            top_share = rng.uniform(0.08, 0.24)
            unsigned_ratio = rng.uniform(0.0, 0.06)
            net_anom = rng.uniform(0.0, 0.12)

            if label == "cpu_bottleneck":
                cpu = rng.uniform(82, 99)
                freq_ratio = rng.uniform(0.95, 1.12)
                top_share = rng.uniform(0.35, 0.72)
                temp = 58.0 + 0.25 * cpu + rng.normal(0, 2.5)
                temp_slope = rng.uniform(0.2, 0.9)
            elif label == "ram_pressure":
                ram = rng.uniform(84, 98.5)
                swap = rng.uniform(45, 88)
                disk = rng.uniform(35, 65)
                latency = rng.uniform(6.0, 15.0)
                top_share = rng.uniform(0.18, 0.40)
            elif label == "disk_io_bottleneck":
                disk = rng.uniform(86, 100)
                latency = rng.uniform(18.0, 65.0)
                cpu = rng.uniform(25, 62)
                swap = rng.uniform(18, 45)
            elif label == "thermal_limitation":
                cpu = rng.uniform(55, 86)
                temp = rng.uniform(89.0, 101.0)
                temp_slope = rng.uniform(0.8, 2.4)
                freq_ratio = rng.uniform(0.42, 0.72)  # Thermal throttling clock drop
            elif label == "excessive_background":
                procs = rng.integers(210, 340)
                cpu = rng.uniform(58, 79)
                ram = rng.uniform(66, 83)
                top_share = rng.uniform(0.05, 0.14)  # Distributed across many processes
                unsigned_ratio = rng.uniform(0.04, 0.14)
            elif label == "suspicious_process":
                cpu = rng.uniform(64, 95)
                temp = rng.uniform(72, 91)
                top_share = rng.uniform(0.45, 0.85)
                unsigned_ratio = rng.uniform(0.14, 0.36)
                net_anom = rng.uniform(0.55, 0.96)
            elif label == "multiple_bottlenecks":
                cpu = rng.uniform(82, 98)
                ram = rng.uniform(84, 97)
                swap = rng.uniform(52, 90)
                disk = rng.uniform(76, 98)
                latency = rng.uniform(16.0, 48.0)
                temp = rng.uniform(88.0, 99.0)
                freq_ratio = rng.uniform(0.48, 0.76)
                temp_slope = rng.uniform(0.7, 2.0)

            rows.append(
                {
                    "cpu_percent": round(float(np.clip(cpu + rng.normal(0, 4.8), 1, 100)), 2),
                    "cpu_freq_ratio": round(float(np.clip(freq_ratio + rng.normal(0, 0.05), 0.3, 1.3)), 3),
                    "ram_percent": round(float(np.clip(ram + rng.normal(0, 5.2), 5, 99.8)), 2),
                    "swap_percent": round(float(np.clip(swap + rng.normal(0, 6.5), 0, 100)), 2),
                    "disk_percent": round(float(np.clip(disk + rng.normal(0, 6.0), 0, 100)), 2),
                    "disk_latency_ms": round(float(np.clip(latency + rng.normal(0, 3.2), 0.2, 120)), 2),
                    "process_count": int(max(30, procs + rng.integers(-18, 19))),
                    "cpu_temp_c": round(float(np.clip(temp + rng.normal(0, 3.2), 30, 105)), 2),
                    "temp_slope": round(float(np.clip(temp_slope + rng.normal(0, 0.22), -1.5, 4.0)), 3),
                    "top_proc_cpu_share": round(float(np.clip(top_share + rng.normal(0, 0.06), 0.02, 0.98)), 3),
                    "unsigned_proc_ratio": round(float(np.clip(unsigned_ratio + rng.normal(0, 0.035), 0.0, 0.8)), 3),
                    "net_anomaly_score": round(float(np.clip(net_anom + rng.normal(0, 0.08), 0.0, 1.0)), 3),
                    "label": label,
                }
            )

    df = pd.DataFrame(rows).sample(frac=1.0, random_state=seed).reset_index(drop=True)
    return df


def _generate_thermal_timeseries(n_steps: int = 2400, seed: int = SEED) -> pd.DataFrame:
    """Sequential thermal trajectory sampled every 5 seconds for chronological splits."""
    rng = np.random.default_rng(seed)
    ambient = 26.0
    temp = 45.0
    temps, cpus, gpus, freqs = [], [], [], []
    for t in range(n_steps):
        # Multi-minute thermal regimes so 5m predictions have real temporal structure
        wave = 42.0 + 26.0 * np.sin(t / 110.0) + 14.0 * np.sin(t / 48.0)
        burst = 20.0 if (t % 300) in range(40, 150) else 0.0
        cpu = float(np.clip(wave + burst + rng.normal(0, 3.2), 5.0, 99.0))
        gpu = float(np.clip(0.55 * cpu + 8.0 * np.cos(t / 70.0) + rng.normal(0, 2.8), 2.0, 98.0))
        freq_ratio = float(np.clip(1.08 - max(0.0, (temp - 87.0) * 0.045) + rng.normal(0, 0.015), 0.45, 1.15))
        equilibrium = ambient + 0.44 * cpu + 0.18 * gpu + (10.0 if freq_ratio > 0.98 and cpu > 68 else 0.0)
        temp = float(np.clip(temp + 0.10 * (equilibrium - temp) + rng.normal(0, 0.30), 32.0, 104.0))
        temps.append(round(temp, 2))
        cpus.append(round(cpu, 2))
        gpus.append(round(gpu, 2))
        freqs.append(round(freq_ratio, 3))

    df = pd.DataFrame(
        {
            "step": np.arange(n_steps),
            "cpu_temp_c": temps,
            "cpu_percent": cpus,
            "gpu_percent": gpus,
            "cpu_freq_ratio": freqs,
        }
    )
    df["temp_lag_1"] = df["cpu_temp_c"].shift(1)
    df["temp_lag_3"] = df["cpu_temp_c"].shift(3)
    df["temp_rolling_mean_5"] = df["cpu_temp_c"].rolling(5).mean()
    df["temp_slope_5"] = (df["cpu_temp_c"] - df["cpu_temp_c"].shift(5)) / 5.0
    # 1 step = 5 seconds -> 30s = +6 steps, 60s = +12 steps, 5m = +60 steps
    df["target_30s"] = df["cpu_temp_c"].shift(-6)
    df["target_60s"] = df["cpu_temp_c"].shift(-12)
    df["target_5m"] = df["cpu_temp_c"].shift(-60)
    return df.dropna().reset_index(drop=True)


def _generate_static_pe_dataset(n_samples: int = 2200, seed: int = SEED) -> pd.DataFrame:
    rng = np.random.default_rng(seed + 7)
    rows = []
    for i in range(n_samples):
        is_malicious = i >= (n_samples // 2)
        if not is_malicious:
            size_kb = float(rng.lognormal(mean=5.8, sigma=1.1))
            entropy = float(np.clip(rng.normal(5.7, 0.75), 1.5, 7.6))
            sections = int(rng.integers(3, 8))
            max_sec_ent = float(np.clip(entropy + rng.uniform(0.1, 0.6), 2.0, 7.75))
            imports = int(rng.integers(35, 190))
            susp_apis = int(rng.integers(0, 3))
            signed = int(rng.random() < 0.84)
            wx_sec = int(rng.random() < 0.05)
            temp_path = int(rng.random() < 0.06)
        else:
            size_kb = float(rng.lognormal(mean=5.1, sigma=1.3))
            entropy = float(np.clip(rng.normal(7.35, 0.48), 5.2, 7.99))
            sections = int(rng.integers(2, 11))
            max_sec_ent = float(np.clip(entropy + rng.uniform(0.15, 0.55), 5.8, 8.0))
            imports = int(rng.integers(4, 75))
            susp_apis = int(rng.integers(2, 11))
            signed = int(rng.random() < 0.09)
            wx_sec = int(rng.random() < 0.62)
            temp_path = int(rng.random() < 0.68)

        rows.append(
            {
                "file_size_kb": round(min(size_kb, 45000.0), 2),
                "shannon_entropy": round(entropy, 3),
                "section_count": sections,
                "max_section_entropy": round(max_sec_ent, 3),
                "import_count": imports,
                "suspicious_api_count": susp_apis,
                "has_digital_signature": signed,
                "writable_exec_sections": wx_sec,
                "is_temp_path": temp_path,
                "is_malicious": int(is_malicious),
            }
        )
    return pd.DataFrame(rows).sample(frac=1.0, random_state=seed).reset_index(drop=True)


def train_bottleneck_and_ablation() -> Dict[str, Any]:
    df = _generate_bottleneck_dataset()
    df.to_csv(DATASETS_DIR / "system_telemetry_dataset.csv", index=False)

    X = df[BOTTLENECK_FEATURES].copy()
    le = LabelEncoder()
    le.fit(BOTTLENECK_CLASSES)
    y = le.transform(df["label"])

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=SEED, stratify=y
    )

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    models_spec = {
        "logistic_regression": (
            LogisticRegression(max_iter=1500, random_state=SEED),
            True,
        ),
        "decision_tree": (
            DecisionTreeClassifier(max_depth=10, random_state=SEED),
            False,
        ),
        "random_forest": (
            RandomForestClassifier(n_estimators=180, max_depth=14, random_state=SEED, n_jobs=-1),
            False,
        ),
        "xgboost": (
            xgb.XGBClassifier(
                n_estimators=160,
                max_depth=6,
                learning_rate=0.08,
                subsample=0.9,
                colsample_bytree=0.9,
                random_state=SEED,
                eval_metric="mlogloss",
            ),
            False,
        ),
    }

    comparisons: Dict[str, Any] = {}
    trained_models: Dict[str, Any] = {}

    for name, (clf, needs_scaled) in models_spec.items():
        Xtr = X_train_scaled if needs_scaled else X_train.values
        Xte = X_test_scaled if needs_scaled else X_test.values
        clf.fit(Xtr, y_train)
        t0 = time.perf_counter()
        preds = clf.predict(Xte)
        probs = clf.predict_proba(Xte)
        elapsed_ms = ((time.perf_counter() - t0) / len(Xte)) * 1000.0

        cm = confusion_matrix(y_test, preds).tolist()
        roc = float(roc_auc_score(y_test, probs, multi_class="ovr", average="macro"))
        comparisons[name] = {
            "accuracy": round(float(accuracy_score(y_test, preds)), 4),
            "precision": round(float(precision_score(y_test, preds, average="macro", zero_division=0)), 4),
            "recall": round(float(recall_score(y_test, preds, average="macro", zero_division=0)), 4),
            "f1_score": round(float(f1_score(y_test, preds, average="macro", zero_division=0)), 4),
            "roc_auc": round(roc, 4),
            "inference_time_ms": round(elapsed_ms, 4),
            "confusion_matrix": cm,
            "class_labels": le.classes_.tolist(),
        }
        trained_models[name] = clf

    # Isolation Forest trained ONLY on normal samples for anomaly detection
    normal_idx = le.transform(["normal"])[0]
    X_normal_train = X_train[y_train == normal_idx].values
    iso_forest = IsolationForest(n_estimators=150, contamination=0.04, random_state=SEED)
    iso_forest.fit(X_normal_train)

    # Cross-Domain Ablation Study (Experiments A, B, C, D)
    ablation_groups = {
        "Exp A: Resource Telemetry Only": [
            "cpu_percent",
            "ram_percent",
            "swap_percent",
            "disk_percent",
            "disk_latency_ms",
            "process_count",
        ],
        "Exp B: Resource + Thermal": [
            "cpu_percent",
            "ram_percent",
            "swap_percent",
            "disk_percent",
            "disk_latency_ms",
            "process_count",
            "cpu_temp_c",
            "temp_slope",
            "cpu_freq_ratio",
        ],
        "Exp C: Resource + Security": [
            "cpu_percent",
            "ram_percent",
            "swap_percent",
            "disk_percent",
            "disk_latency_ms",
            "process_count",
            "top_proc_cpu_share",
            "unsigned_proc_ratio",
            "net_anomaly_score",
        ],
        "Exp D: Combined Cross-Domain": BOTTLENECK_FEATURES,
    }

    ablation_results = []
    for exp_name, cols in ablation_groups.items():
        clf_ab = xgb.XGBClassifier(
            n_estimators=120,
            max_depth=5,
            learning_rate=0.08,
            random_state=SEED,
            eval_metric="mlogloss",
        )
        clf_ab.fit(X_train[cols].values, y_train)
        t0 = time.perf_counter()
        p_ab = clf_ab.predict(X_test[cols].values)
        lat_ms = ((time.perf_counter() - t0) / len(X_test)) * 1000.0
        # False-positive rate on normal class
        is_norm_true = y_test == normal_idx
        is_norm_pred = p_ab == normal_idx
        fpr = float(np.sum((~is_norm_pred) & is_norm_true) / max(1, np.sum(is_norm_true)))
        ablation_results.append(
            {
                "experiment": exp_name,
                "feature_count": len(cols),
                "accuracy": round(float(accuracy_score(y_test, p_ab)), 4),
                "precision": round(float(precision_score(y_test, p_ab, average="macro", zero_division=0)), 4),
                "recall": round(float(recall_score(y_test, p_ab, average="macro", zero_division=0)), 4),
                "f1_score": round(float(f1_score(y_test, p_ab, average="macro", zero_division=0)), 4),
                "false_positive_rate": round(fpr, 4),
                "inference_time_ms": round(lat_ms, 4),
            }
        )

    # Save baseline distribution statistics for drift monitoring (PSI / KS)
    baseline_profile = {}
    for col in BOTTLENECK_FEATURES:
        vals = X_train[col].values
        hist_counts, bin_edges = np.histogram(vals, bins=10)
        baseline_profile[col] = {
            "mean": round(float(np.mean(vals)), 4),
            "std": round(float(np.std(vals)), 4),
            "min": round(float(np.min(vals)), 4),
            "max": round(float(np.max(vals)), 4),
            "sample_values": vals[:300].round(4).tolist(),
            "bin_edges": bin_edges.round(4).tolist(),
            "bin_proportions": (hist_counts / max(1, np.sum(hist_counts))).round(6).tolist(),
        }

    bundle = {
        "version": "bottleneck-xgb-v2.4.0",
        "features": BOTTLENECK_FEATURES,
        "classes": le.classes_.tolist(),
        "label_encoder": le,
        "scaler": scaler,
        "primary_model": trained_models["xgboost"],
        "random_forest": trained_models["random_forest"],
        "isolation_forest": iso_forest,
        "baseline_profile": baseline_profile,
        "trained_at": datetime.now(timezone.utc).isoformat(),
    }
    joblib.dump(bundle, ARTIFACTS_DIR / "bottleneck_bundle.joblib")

    return {
        "models": comparisons,
        "ablation_study": ablation_results,
        "dataset_rows": len(df),
        "train_rows": len(X_train),
        "test_rows": len(X_test),
    }


def train_thermal_forecasters() -> Dict[str, Any]:
    df = _generate_thermal_timeseries()
    df.to_csv(DATASETS_DIR / "thermal_timeseries_dataset.csv", index=False)

    # Strict chronological split (no future leakage)
    split_idx = int(len(df) * 0.75)
    train_df = df.iloc[:split_idx]
    test_df = df.iloc[split_idx:]

    X_train = train_df[THERMAL_FEATURES].values
    X_test = test_df[THERMAL_FEATURES].values

    horizons = ["target_30s", "target_60s", "target_5m"]
    horizon_labels = {"target_30s": "30s", "target_60s": "60s", "target_5m": "5m"}

    regressors: Dict[str, Any] = {}
    metrics_summary: Dict[str, Any] = {}

    for h in horizons:
        y_train = train_df[h].values
        y_test = test_df[h].values
        h_key = horizon_labels[h]

        models = {
            "ridge_temporal": Ridge(alpha=1.0),
            "random_forest": RandomForestRegressor(n_estimators=120, max_depth=10, random_state=SEED, n_jobs=-1),
            "xgboost": xgb.XGBRegressor(
                n_estimators=140,
                max_depth=5,
                learning_rate=0.07,
                subsample=0.9,
                random_state=SEED,
            ),
        }

        metrics_summary[h_key] = {}
        regressors[h_key] = {}
        for m_name, reg in models.items():
            reg.fit(X_train, y_train)
            preds = reg.predict(X_test)
            residuals = y_test - preds
            metrics_summary[h_key][m_name] = {
                "mae": round(float(mean_absolute_error(y_test, preds)), 3),
                "rmse": round(float(root_mean_squared_error(y_test, preds)), 3),
                "r2": round(float(r2_score(y_test, preds)), 4),
                "residual_std": round(float(np.std(residuals)), 3),
            }
            regressors[h_key][m_name] = {
                "model": reg,
                "residual_std": float(np.std(residuals)),
            }

    bundle = {
        "version": "thermal-forecaster-v2.4.0",
        "features": THERMAL_FEATURES,
        "regressors": regressors,
        "metrics": metrics_summary,
        "trained_at": datetime.now(timezone.utc).isoformat(),
    }
    joblib.dump(bundle, ARTIFACTS_DIR / "thermal_bundle.joblib")
    return {
        "horizons": metrics_summary,
        "train_rows": len(train_df),
        "test_rows": len(test_df),
    }


def train_malware_static_classifier() -> Dict[str, Any]:
    df = _generate_static_pe_dataset()
    df.to_csv(DATASETS_DIR / "static_pe_malware_dataset.csv", index=False)

    X = df[STATIC_PE_FEATURES].values
    y = df["is_malicious"].values

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=SEED, stratify=y
    )

    rf = RandomForestClassifier(n_estimators=150, max_depth=12, random_state=SEED, n_jobs=-1)
    xgbc = xgb.XGBClassifier(
        n_estimators=140, max_depth=5, learning_rate=0.08, random_state=SEED, eval_metric="logloss"
    )

    results = {}
    for name, clf in [("random_forest", rf), ("xgboost", xgbc)]:
        clf.fit(X_train, y_train)
        t0 = time.perf_counter()
        preds = clf.predict(X_test)
        probs = clf.predict_proba(X_test)[:, 1]
        elapsed_ms = ((time.perf_counter() - t0) / len(X_test)) * 1000.0
        results[name] = {
            "accuracy": round(float(accuracy_score(y_test, preds)), 4),
            "precision": round(float(precision_score(y_test, preds, zero_division=0)), 4),
            "recall": round(float(recall_score(y_test, preds, zero_division=0)), 4),
            "f1_score": round(float(f1_score(y_test, preds, zero_division=0)), 4),
            "roc_auc": round(float(roc_auc_score(y_test, probs)), 4),
            "pr_auc": round(float(average_precision_score(y_test, probs)), 4),
            "confusion_matrix": confusion_matrix(y_test, preds).tolist(),
            "class_labels": ["benign", "suspicious_pe"],
            "inference_time_ms": round(elapsed_ms, 4),
        }

    bundle = {
        "version": "malware-static-pe-v2.4.0",
        "features": STATIC_PE_FEATURES,
        "primary_model": xgbc,
        "random_forest": rf,
        "trained_at": datetime.now(timezone.utc).isoformat(),
    }
    joblib.dump(bundle, ARTIFACTS_DIR / "malware_static_bundle.joblib")
    return {
        "models": results,
        "dataset_rows": len(df),
        "domain_note": "Trained exclusively on static PE/file-structure features; not applied to memory-forensic schemas.",
    }


def run_self_supervised_experiment() -> Dict[str, Any]:
    """Train a masked telemetry reconstruction autoencoder (MLPRegressor) on normal telemetry."""
    df = pd.read_csv(DATASETS_DIR / "system_telemetry_dataset.csv")
    normal_df = df[df["label"] == "normal"][BOTTLENECK_FEATURES]
    anomaly_df = df[df["label"] != "normal"][BOTTLENECK_FEATURES]

    scaler = StandardScaler()
    X_norm = scaler.fit_transform(normal_df.values)
    X_norm_train, X_norm_test = train_test_split(X_norm, test_size=0.25, random_state=SEED)
    X_anom_test = scaler.transform(anomaly_df.sample(n=min(300, len(anomaly_df)), random_state=SEED).values)

    rng = np.random.default_rng(SEED)
    # Create masked inputs (mask 25% of features to 0) and train autoencoder to reconstruct full vector
    mask = rng.random(X_norm_train.shape) < 0.25
    X_masked_train = X_norm_train.copy()
    X_masked_train[mask] = 0.0

    ae = MLPRegressor(hidden_layer_sizes=(16, 6, 16), max_iter=1000, early_stopping=True, random_state=SEED)
    ae.fit(X_masked_train, X_norm_train)

    err_norm = np.mean((X_norm_test - ae.predict(X_norm_test)) ** 2, axis=1)
    err_anom = np.mean((X_anom_test - ae.predict(X_anom_test)) ** 2, axis=1)

    threshold = float(np.percentile(err_norm, 95))
    y_true = np.concatenate([np.zeros(len(err_norm)), np.ones(len(err_anom))])
    scores = np.concatenate([err_norm, err_anom])
    y_pred = (scores > threshold).astype(int)

    auroc = float(roc_auc_score(y_true, scores))
    fpr = float(np.sum((y_pred == 1) & (y_true == 0)) / max(1, np.sum(y_true == 0)))

    joblib.dump({"scaler": scaler, "autoencoder": ae, "threshold": threshold}, ARTIFACTS_DIR / "self_supervised_ae.joblib")

    return {
        "method": "Masked Telemetry Reconstruction Autoencoder (12->16->6->16->12)",
        "normal_train_samples": len(X_norm_train),
        "threshold_95pct_mse": round(threshold, 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "auroc": round(auroc, 4),
        "false_positive_rate": round(fpr, 4),
        "mean_normal_mse": round(float(np.mean(err_norm)), 4),
        "mean_anomaly_mse": round(float(np.mean(err_anom)), 4),
    }


def run_federated_simulation() -> Dict[str, Any]:
    """Simulate FedAvg across 3 heterogeneous non-IID client hardware profiles vs Local-Only vs Centralized."""
    df = pd.read_csv(DATASETS_DIR / "system_telemetry_dataset.csv")
    # Non-IID multi-class bottleneck detection across 3 distinct client hardware profiles
    le = LabelEncoder()
    le.fit(BOTTLENECK_CLASSES)
    y_all = le.transform(df["label"])
    X_raw = df[BOTTLENECK_FEATURES].values
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X_raw)

    X_train_all, X_test, y_train_all, y_test = train_test_split(
        X_scaled, y_all, test_size=0.2, random_state=SEED, stratify=y_all
    )

    # Non-IID partitioning: each client specializes in a subset of fault modes + normal
    def _idx_for(labels: List[str], frac: float = 1.0) -> np.ndarray:
        ids = le.transform(labels)
        mask = np.isin(y_train_all, ids)
        matched = np.where(mask)[0]
        return matched[: int(len(matched) * frac)]

    idx_norm = np.where(y_train_all == le.transform(["normal"])[0])[0]
    client_splits = [
        (
            "Client A (Ultrabook 8GB)",
            np.concatenate([idx_norm[:100], _idx_for(["thermal_limitation", "cpu_bottleneck"], 0.85)]),
        ),
        (
            "Client B (Workstation 32GB)",
            np.concatenate([idx_norm[100:210], _idx_for(["ram_pressure", "disk_io_bottleneck", "excessive_background"], 0.85)]),
        ),
        (
            "Client C (Gaming / Dev Laptop)",
            np.concatenate([idx_norm[210:], _idx_for(["suspicious_process", "multiple_bottlenecks"], 0.85)]),
        ),
    ]

    # 1. Centralized baseline
    cent = LogisticRegression(max_iter=800, random_state=SEED)
    cent.fit(X_train_all, y_train_all)
    cent_acc = float(accuracy_score(y_test, cent.predict(X_test)))

    # 2. Local-only baselines (evaluated on full global multi-class test set)
    local_metrics = []
    for name, c_idx in client_splits:
        clf_loc = LogisticRegression(max_iter=500, random_state=SEED)
        clf_loc.fit(X_train_all[c_idx], y_train_all[c_idx])
        local_metrics.append(
            {
                "client": name,
                "samples": int(len(c_idx)),
                "local_only_accuracy": round(float(accuracy_score(y_test, clf_loc.predict(X_test))), 4),
            }
        )

    # 3. FedAvg across 6 communication rounds using multi-class softmax SGD updates
    from sklearn.linear_model import SGDClassifier

    n_classes = len(BOTTLENECK_CLASSES)
    n_features = X_train_all.shape[1]
    global_coef = np.zeros((n_classes, n_features))
    global_intercept = np.zeros((n_classes,))
    rounds_history = []
    total_samples = sum(len(idx) for _, idx in client_splits)
    classes_arr = np.arange(n_classes)

    for rnd in range(1, 7):
        weighted_coef = np.zeros_like(global_coef)
        weighted_int = np.zeros_like(global_intercept)
        for _name, c_idx in client_splits:
            clf_c = SGDClassifier(loss="log_loss", max_iter=25, tol=None, learning_rate="constant", eta0=0.08, random_state=SEED + rnd)
            clf_c.coef_ = global_coef.copy()
            clf_c.intercept_ = global_intercept.copy()
            clf_c.classes_ = classes_arr
            for _epoch in range(4):
                clf_c.partial_fit(X_train_all[c_idx], y_train_all[c_idx], classes=classes_arr)
            w = len(c_idx) / total_samples
            weighted_coef += w * clf_c.coef_
            weighted_int += w * clf_c.intercept_
        global_coef = weighted_coef
        global_intercept = weighted_int

        logits = X_test @ global_coef.T + global_intercept
        preds = np.argmax(logits, axis=1)
        rounds_history.append(
            {
                "round": rnd,
                "global_accuracy": round(float(accuracy_score(y_test, preds)), 4),
                "global_f1": round(float(f1_score(y_test, preds, average="macro", zero_division=0)), 4),
                "comm_kb": round(len(client_splits) * n_classes * (n_features + 1) * 8 / 1024.0, 3),
            }
        )

    return {
        "centralized_accuracy": round(cent_acc, 4),
        "fedavg_final_accuracy": rounds_history[-1]["global_accuracy"],
        "fedavg_final_f1": rounds_history[-1]["global_f1"],
        "clients": local_metrics,
        "rounds": rounds_history,
        "privacy_note": "Only model parameter vectors are aggregated across non-IID clients; raw telemetry stays local. Formal differential privacy noise is not enabled in this baseline.",
    }


def main() -> None:
    print("Training IntelliSys AI offline ML models...")
    bottleneck_report = train_bottleneck_and_ablation()
    thermal_report = train_thermal_forecasters()
    malware_report = train_malware_static_classifier()
    ssl_report = run_self_supervised_experiment()
    fed_report = run_federated_simulation()

    full_report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "seed": SEED,
        "bottleneck": bottleneck_report,
        "thermal": thermal_report,
        "malware_static": malware_report,
        "self_supervised": ssl_report,
        "federated_learning": fed_report,
    }
    (ARTIFACTS_DIR / "training_evaluation_report.json").write_text(
        json.dumps(full_report, indent=2), encoding="utf-8"
    )
    print("Training complete! Saved artifacts and training_evaluation_report.json.")


if __name__ == "__main__":
    main()
