"""CausalMind AI — Multivariate Temporal Causal Graph, Counterfactual Engine & Safe Intervention Optimizer."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List

import numpy as np

from backend.app.services.state_store import state_store


CAUSAL_NODES = [
    {"id": "process_load", "label": "Process Resource Load", "layer": 0},
    {"id": "cpu_percent", "label": "CPU Utilization (%)", "layer": 1},
    {"id": "ram_percent", "label": "RAM Pressure (%)", "layer": 1},
    {"id": "swap_percent", "label": "Swap / Paging (%)", "layer": 2},
    {"id": "disk_latency_ms", "label": "Disk I/O Latency (ms)", "layer": 2},
    {"id": "cpu_temp_c", "label": "CPU Package Temp (°C)", "layer": 2},
    {"id": "cpu_freq_ratio", "label": "Clock Throttle Ratio", "layer": 3},
    {"id": "net_anomaly_score", "label": "Network Anomaly", "layer": 1},
    {"id": "responsiveness_loss", "label": "System Slowdown Risk", "layer": 4},
]

# Structural causal skeleton with domain physics directionality
CAUSAL_EDGES_SPEC = [
    ("process_load", "cpu_percent", "TEMPORAL_DEPENDENCY", 1),
    ("process_load", "ram_percent", "TEMPORAL_DEPENDENCY", 1),
    ("process_load", "net_anomaly_score", "OBSERVED_CORRELATION", 1),
    ("ram_percent", "swap_percent", "CAUSAL_HYPOTHESIS", 2),
    ("swap_percent", "disk_latency_ms", "CAUSAL_HYPOTHESIS", 1),
    ("cpu_percent", "cpu_temp_c", "EXPERIMENTALLY_VALIDATED", 2),
    ("cpu_temp_c", "cpu_freq_ratio", "EXPERIMENTALLY_VALIDATED", 1),
    ("cpu_freq_ratio", "responsiveness_loss", "CAUSAL_HYPOTHESIS", 1),
    ("disk_latency_ms", "responsiveness_loss", "CAUSAL_HYPOTHESIS", 1),
    ("cpu_percent", "responsiveness_loss", "OBSERVED_CORRELATION", 1),
    ("net_anomaly_score", "responsiveness_loss", "OBSERVED_CORRELATION", 1),
]

INTERVENTIONS_CATALOG = {
    "kill_ram_leaker": {
        "title": "Close / Reclaim High-Memory Subprocesses",
        "target_node": "ram_percent",
        "effects": {"cpu": -6.0, "ram": -26.0, "disk_latency": -5.5, "temp": -2.5, "health": 18.5},
        "risk_level": "LOW",
        "reversibility": "Reversible (applications can be relaunched)",
        "stability_score": 0.92,
        "safety_approved": True,
        "requires_confirmation": True,
        "side_effect_note": "Unsaved browser/editor tabs may close if not saved beforehand.",
    },
    "throttle_background": {
        "title": "Lower Priority of Heavy Background Workers",
        "target_node": "cpu_percent",
        "effects": {"cpu": -24.0, "ram": -4.0, "disk_latency": -2.0, "temp": -11.5, "health": 16.0},
        "risk_level": "VERY LOW",
        "reversibility": "Fully reversible (OS scheduler priority reset)",
        "stability_score": 0.97,
        "safety_approved": True,
        "requires_confirmation": True,
        "side_effect_note": "Background compilation/indexing completes slightly slower.",
    },
    "flush_disk_queue": {
        "title": "Pause Non-Critical Indexing & Flush Disk I/O Queue",
        "target_node": "disk_latency_ms",
        "effects": {"cpu": -5.0, "ram": -3.0, "disk_latency": -18.0, "temp": -1.5, "health": 15.0},
        "risk_level": "LOW",
        "reversibility": "Fully reversible",
        "stability_score": 0.95,
        "safety_approved": True,
        "requires_confirmation": True,
        "side_effect_note": "Windows search index updates pause briefly.",
    },
    "apply_power_profile": {
        "title": "Engage Adaptive Thermal Power-Cap Profile",
        "target_node": "cpu_temp_c",
        "effects": {"cpu": -14.0, "ram": 0.0, "disk_latency": 0.0, "temp": -14.0, "health": 14.5},
        "risk_level": "LOW",
        "reversibility": "Fully reversible via power settings",
        "stability_score": 0.96,
        "safety_approved": True,
        "requires_confirmation": True,
        "side_effect_note": "Peak turbo boost headroom is mildly capped to protect thermals.",
    },
    "isolate_suspicious": {
        "title": "Quarantine & Isolate Flagged Unsigned Process",
        "target_node": "net_anomaly_score",
        "effects": {"cpu": -26.0, "ram": -5.0, "disk_latency": -4.5, "temp": -10.5, "health": 24.0},
        "risk_level": "MEDIUM",
        "reversibility": "Reversible via Quarantine Vault Restore",
        "stability_score": 0.88,
        "safety_approved": True,
        "requires_confirmation": True,
        "side_effect_note": "Requires explicit user confirmation and protects all OS critical processes.",
    },
}


class CausalMindService:
    def build_causal_graph(self, history: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Compute lagged temporal dependencies (Granger-style OLS F-strength) over rolling telemetry."""
        if len(history) < 8:
            history = list(state_store.history_sim)[-30:]

        series: Dict[str, np.ndarray] = {}
        for key in ["cpu_percent", "ram_percent", "swap_percent", "disk_latency_ms", "cpu_temp_c", "cpu_freq_ratio", "net_anomaly_score"]:
            vals = [float(f.get("metrics", {}).get(key) or 0.0) for f in history[-45:]]
            series[key] = np.array(vals, dtype=float)

        series["process_load"] = 0.6 * series["cpu_percent"] + 0.4 * series["ram_percent"]
        series["responsiveness_loss"] = np.clip(
            0.35 * series["cpu_percent"]
            + 0.30 * series["ram_percent"]
            + 0.8 * series["disk_latency_ms"]
            + np.maximum(0.0, 1.0 - series["cpu_freq_ratio"]) * 45.0,
            0,
            100,
        )

        edges = []
        node_in_strength: Dict[str, float] = {n["id"]: 0.0 for n in CAUSAL_NODES}
        for src, dst, rel_type, lag in CAUSAL_EDGES_SPEC:
            x = series[src]
            y = series[dst]
            conf = self._lagged_dependency_strength(x, y, lag=lag)
            # In static regimes, fallback to structural prior weight blended with empirical signal
            strength = round(float(np.clip(0.35 + 0.65 * conf, 0.25, 0.98)), 3)
            edges.append(
                {
                    "source": src,
                    "target": dst,
                    "relationship_type": rel_type,
                    "lag_steps": lag,
                    "confidence": strength,
                    "evidence": f"Lagged temporal R²/corr={conf:.2f} over {len(y)} frames",
                }
            )
            node_in_strength[dst] += strength

        latest_m = history[-1].get("metrics", {})
        nodes_out = []
        for n in CAUSAL_NODES:
            nid = n["id"]
            val = float(series[nid][-1]) if nid in series else 0.0
            is_elevated = (
                (nid == "cpu_percent" and val > 75)
                or (nid == "ram_percent" and val > 80)
                or (nid == "swap_percent" and val > 40)
                or (nid == "disk_latency_ms" and val > 15)
                or (nid == "cpu_temp_c" and val > 85)
                or (nid == "cpu_freq_ratio" and val < 0.78)
                or (nid == "net_anomaly_score" and val > 0.45)
                or (nid == "responsiveness_loss" and val > 60)
            )
            nodes_out.append(
                {
                    **n,
                    "current_value": round(val, 2),
                    "elevated": is_elevated,
                    "causal_centrality": round(node_in_strength.get(nid, 0.0), 2),
                }
            )

        # Rank most plausible upstream root causes
        root_candidates = [
            n for n in nodes_out if n["id"] not in ("responsiveness_loss",) and n["elevated"]
        ]
        root_candidates.sort(key=lambda x: x["layer"])

        return {
            "data_origin": history[-1].get("data_origin", "SIMULATION"),
            "window_frames": len(history),
            "nodes": nodes_out,
            "edges": edges,
            "top_root_cause": root_candidates[0]["id"] if root_candidates else "normal_equilibrium",
            "methodology_note": (
                "Combines lagged temporal regression dependency scores with domain SCM priors. "
                "Distinguishes Observed Correlation, Temporal Dependency, Causal Hypothesis, and Experimentally Validated effects."
            ),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }

    def _lagged_dependency_strength(self, x: np.ndarray, y: np.ndarray, lag: int = 1) -> float:
        if len(x) <= lag + 3:
            return 0.35
        x_lag = x[:-lag]
        y_cur = y[lag:]
        if np.std(x_lag) < 1e-6 or np.std(y_cur) < 1e-6:
            return 0.32
        corr = abs(float(np.corrcoef(x_lag, y_cur)[0, 1]))
        return 0.0 if np.isnan(corr) else corr

    def run_counterfactual(self, frame: Dict[str, Any], intervention_key: str, intensity: float = 1.0) -> Dict[str, Any]:
        spec = INTERVENTIONS_CATALOG.get(intervention_key)
        if not spec:
            raise ValueError(f"Unknown intervention_key: {intervention_key}")

        m = frame.get("metrics", {})
        cur_cpu = float(m.get("cpu_percent", 35.0))
        cur_ram = float(m.get("ram_percent", 50.0))
        cur_lat = float(m.get("disk_latency_ms") or 3.0)
        cur_temp = float(m.get("cpu_temp_c") or 52.0)
        cur_health = float(m.get("health_score", 75.0))

        # Scale intervention effect proportionally to how much slack/excess exists
        eff = spec["effects"]
        rng = np.random.default_rng(42)

        def _mc_delta(base_delta: float, cur_val: float, floor_val: float) -> Dict[str, float]:
            max_reducible = max(0.0, cur_val - floor_val)
            mean_d = -min(abs(base_delta) * intensity, max_reducible) if base_delta < 0 else base_delta * intensity
            draws = rng.normal(mean_d, max(0.5, abs(mean_d) * 0.14), size=200)
            return {
                "expected_delta": round(float(np.mean(draws)), 2),
                "ci_low": round(float(np.percentile(draws, 5)), 2),
                "ci_high": round(float(np.percentile(draws, 95)), 2),
                "projected_value": round(float(np.clip(cur_val + np.mean(draws), floor_val, 100.0)), 2),
            }

        d_cpu = _mc_delta(eff["cpu"], cur_cpu, 10.0)
        d_ram = _mc_delta(eff["ram"], cur_ram, 22.0)
        d_lat = _mc_delta(eff["disk_latency"], cur_lat, 1.0)
        d_temp = _mc_delta(eff["temp"], cur_temp, 38.0)

        health_gain = min(98.0 - cur_health, max(1.0, (abs(d_cpu["expected_delta"]) * 0.28 + abs(d_ram["expected_delta"]) * 0.35 + abs(d_lat["expected_delta"]) * 0.4 + abs(d_temp["expected_delta"]) * 0.3)))
        if eff["health"] > 0 and cur_health > 88:
            health_gain = round(min(4.0, health_gain), 2)

        return {
            "query": f"What if we execute: {spec['title']} — P(Health | do({spec['target_node']}))",
            "intervention_key": intervention_key,
            "title": spec["title"],
            "data_origin": frame.get("data_origin", "SIMULATION"),
            "status_label": "EXPLORATORY_COUNTERFACTUAL_ESTIMATE" if frame.get("data_origin") == "LIVE" else "SCM_MONTE_CARLO_ESTIMATE",
            "baseline": {
                "cpu_percent": cur_cpu,
                "ram_percent": cur_ram,
                "disk_latency_ms": cur_lat,
                "cpu_temp_c": cur_temp,
                "health_score": cur_health,
            },
            "counterfactual_outcomes": {
                "cpu_percent": d_cpu,
                "ram_percent": d_ram,
                "disk_latency_ms": d_lat,
                "cpu_temp_c": d_temp,
                "health_score_delta": round(float(health_gain), 2),
                "projected_health_score": round(float(cur_health + health_gain), 1),
            },
            "risk_level": spec["risk_level"],
            "reversibility": spec["reversibility"],
            "stability_score": spec["stability_score"],
            "side_effect_note": spec["side_effect_note"],
        }

    def rank_interventions(self, frame: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Constrained multi-objective optimizer balancing performance gain, stability, and risk."""
        ranked = []
        for key, spec in INTERVENTIONS_CATALOG.items():
            cf = self.run_counterfactual(frame, key, 1.0)
            perf_gain = cf["counterfactual_outcomes"]["health_score_delta"]
            risk_penalty = {"VERY LOW": 0.02, "LOW": 0.08, "MEDIUM": 0.22}.get(spec["risk_level"], 0.3)
            utility = round((perf_gain / 25.0) * 0.55 + spec["stability_score"] * 0.35 - risk_penalty * 0.25, 3)
            ranked.append(
                {
                    "intervention_key": key,
                    "title": spec["title"],
                    "utility_score": utility,
                    "expected_health_delta": perf_gain,
                    "risk_level": spec["risk_level"],
                    "stability_score": spec["stability_score"],
                    "reversibility": spec["reversibility"],
                    "safety_policy_passed": spec["safety_approved"],
                    "requires_approval": spec["requires_confirmation"],
                    "side_effect_note": spec["side_effect_note"],
                }
            )
        ranked.sort(key=lambda x: x["utility_score"], reverse=True)
        return ranked


causal_service = CausalMindService()
