"""Generate a publication-grade Research Paper PDF for Koustav Chatterjee (Department of ECE, 2nd Year)."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT_DIR = Path(__file__).resolve().parents[1]
REPORT_JSON = ROOT_DIR / "ml" / "artifacts" / "training_evaluation_report.json"
OUT_PDF = ROOT_DIR / "research" / "IntelliSys_AI_Research_Paper_Koustav_Chatterjee.pdf"
FIG_ABLATION = ROOT_DIR / "research" / "fig_ablation.png"
FIG_FEDAVG = ROOT_DIR / "research" / "fig_fedavg.png"


def _build_figures(rep: dict) -> None:
    ab = rep["bottleneck"]["ablation_study"]
    labels = ["Exp A\nResource", "Exp B\n+Thermal", "Exp C\n+Security", "Exp D\nCombined"]
    accs = [x["accuracy"] * 100 for x in ab]
    f1s = [x["f1_score"] * 100 for x in ab]

    plt.figure(figsize=(6.2, 3.0), dpi=200)
    x = range(len(labels))
    w = 0.35
    plt.bar([i - w / 2 for i in x], accs, width=w, label="Accuracy (%)", color="#0E7490")
    plt.bar([i + w / 2 for i in x], f1s, width=w, label="Macro F1 (%)", color="#6D28D9")
    plt.ylim(75, 102)
    plt.xticks(list(x), labels, fontsize=8.5)
    plt.ylabel("Score (%)", fontsize=9)
    plt.title("Cross-Domain Ablation Study (Held-Out Test N=640)", fontsize=10, fontweight="bold")
    plt.grid(axis="y", linestyle="--", alpha=0.35)
    plt.legend(fontsize=8)
    for i, v in enumerate(accs):
        plt.text(i - w / 2, v + 0.4, f"{v:.1f}", ha="center", fontsize=7.5)
    for i, v in enumerate(f1s):
        plt.text(i + w / 2, v + 0.4, f"{v:.1f}", ha="center", fontsize=7.5)
    plt.tight_layout()
    plt.savefig(FIG_ABLATION)
    plt.close()

    fed = rep["federated_learning"]
    rounds = [r["round"] for r in fed["rounds"]]
    g_acc = [r["global_accuracy"] * 100 for r in fed["rounds"]]
    g_f1 = [r["global_f1"] * 100 for r in fed["rounds"]]
    cent = fed["centralized_accuracy"] * 100
    local_avg = sum(c["local_only_accuracy"] for c in fed["clients"]) / len(fed["clients"]) * 100

    plt.figure(figsize=(6.2, 3.0), dpi=200)
    plt.plot(rounds, g_acc, marker="o", linewidth=2, label="FedAvg Global Accuracy (%)", color="#059669")
    plt.plot(rounds, g_f1, marker="s", linewidth=1.8, linestyle="--", label="FedAvg Macro F1 (%)", color="#7C3AED")
    plt.axhline(cent, color="#0284C7", linestyle=":", linewidth=1.5, label=f"Centralized ({cent:.1f}%)")
    plt.axhline(local_avg, color="#DC2626", linestyle="-.", linewidth=1.5, label=f"Local-Only Mean ({local_avg:.1f}%)")
    plt.ylim(30, 104)
    plt.xticks(rounds, [f"Round {r}" for r in rounds], fontsize=8.5)
    plt.ylabel("Score (%)", fontsize=9)
    plt.title("Non-IID Federated Learning (FedAvg) Convergence Across 3 Clients", fontsize=10, fontweight="bold")
    plt.grid(True, linestyle="--", alpha=0.35)
    plt.legend(fontsize=7.5, loc="lower right")
    plt.tight_layout()
    plt.savefig(FIG_FEDAVG)
    plt.close()


def _styled_table(rows: list, col_widths=None, wrap_cells: bool = False) -> Table:
    if wrap_cells:
        cell_st = ParagraphStyle("TblCell", fontSize=7.9, leading=10.5, textColor=colors.HexColor("#1E293B"))
        hdr_st = ParagraphStyle("TblHdr", fontName="Helvetica-Bold", fontSize=8.2, leading=10.5, textColor=colors.white)
        wrapped = []
        for r_idx, row in enumerate(rows):
            st = hdr_st if r_idx == 0 else cell_st
            wrapped.append([Paragraph(str(c), st) for c in row])
        rows = wrapped
    tbl = Table(rows, colWidths=col_widths, hAlign="CENTER")
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.2),
                ("ALIGN", (1, 1), (-1, -1), "CENTER"),
                ("ALIGN", (0, 0), (0, -1), "LEFT"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("GRID", (0, 0), (-1, -1), 0.45, colors.HexColor("#CBD5E1")),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return tbl


def build_pdf() -> None:
    rep = json.loads(REPORT_JSON.read_text(encoding="utf-8"))
    _build_figures(rep)

    doc = SimpleDocTemplate(
        str(OUT_PDF),
        pagesize=A4,
        topMargin=52,
        bottomMargin=50,
        leftMargin=50,
        rightMargin=50,
        title="IntelliSys AI & CausalMind AI — Research Paper",
        author="Koustav Chatterjee",
    )

    base = getSampleStyleSheet()
    title_st = ParagraphStyle(
        "PaperTitle",
        parent=base["Title"],
        fontName="Helvetica-Bold",
        fontSize=16.5,
        leading=21,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=8,
    )
    author_st = ParagraphStyle(
        "AuthorLine",
        parent=base["Normal"],
        fontName="Helvetica-Bold",
        fontSize=11,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#0E7490"),
        spaceAfter=2,
    )
    affil_st = ParagraphStyle(
        "Affiliation",
        parent=base["Normal"],
        fontSize=9,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#475569"),
        spaceAfter=14,
    )
    h1_st = ParagraphStyle(
        "SecH1",
        parent=base["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=11.5,
        leading=15,
        textColor=colors.HexColor("#0F172A"),
        spaceBefore=11,
        spaceAfter=5,
    )
    h2_st = ParagraphStyle(
        "SecH2",
        parent=base["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=10,
        leading=13,
        textColor=colors.HexColor("#0E7490"),
        spaceBefore=7,
        spaceAfter=3,
    )
    body_st = ParagraphStyle(
        "Body",
        parent=base["Normal"],
        fontSize=9.3,
        leading=13.4,
        alignment=TA_JUSTIFY,
        textColor=colors.HexColor("#1E293B"),
        spaceAfter=6,
    )
    abstract_st = ParagraphStyle(
        "AbstractBox",
        parent=base["Normal"],
        fontSize=8.9,
        leading=12.6,
        alignment=TA_JUSTIFY,
        textColor=colors.HexColor("#1E293B"),
        leftIndent=10,
        rightIndent=10,
        spaceAfter=8,
    )
    caption_st = ParagraphStyle(
        "Caption",
        parent=base["Normal"],
        fontSize=8.2,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#475569"),
        spaceBefore=3,
        spaceAfter=10,
    )
    ref_st = ParagraphStyle(
        "RefItem",
        parent=base["Normal"],
        fontSize=8.4,
        leading=11.5,
        alignment=TA_LEFT,
        leftIndent=14,
        firstLineIndent=-14,
        spaceAfter=4,
    )

    story = []

    # Header
    story.append(
        Paragraph(
            "IntelliSys AI & CausalMind AI: Cross-Domain Explainable Computer Health Diagnosis, "
            "Thermal Forecasting, Behavioral Security Analysis, and Counterfactual Digital Twin Optimization",
            title_st,
        )
    )
    story.append(Paragraph("Koustav Chatterjee", author_st))
    story.append(
        Paragraph(
            "Department of Electronics and Communication Engineering (ECE), 2nd Year<br/>"
            "B.Tech Research Project | IntelliSys AI v2.4.0 | Author: Koustav Chatterjee",
            affil_st,
        )
    )

    # Abstract
    story.append(
        Paragraph(
            "<b>Abstract—</b>Modern personal computers and workstations frequently suffer from interacting performance "
            "degradations spanning compute saturation, virtual-memory pagefile thrashing, storage I/O queue contention, "
            "thermal throttling, and anomalous background or malicious processes. Conventional monitoring utilities report "
            "isolated resource counters and static threshold alerts, failing to separate statistical correlation from causal "
            "root causes or to verify whether remediation actions produce measurable improvement. Furthermore, web-based "
            "diagnostic interfaces cannot inspect operating-system internals directly because browsers execute within strict "
            "security sandboxes. To address these limitations, this paper presents <b>IntelliSys AI</b> and its research "
            "extension <b>CausalMind AI</b>—a full-stack hybrid diagnostic, predictive analytics, and cybersecurity platform. "
            "A localhost-only, token-authenticated Python agent bridges live OS kernel telemetry (CPU, RAM, disk, network, "
            "process trees, and exposed thermal sensors) to a FastAPI backend and React observability interface, while a "
            "deterministic physics-coupled simulation mode supports reproducible evaluation without risking host hardware. "
            "Offline-trained XGBoost, Random Forest, Isolation Forest, Ridge temporal regressors, and a self-supervised masked "
            "reconstruction autoencoder are paired with exact TreeSHAP additive attributions. In our controlled cross-domain "
            "ablation evaluation (<i>N</i> = 640 held-out samples), fusing resource, thermal, and security telemetry raised "
            "bottleneck classification accuracy from 84.38% (resource-only) to 99.84% (combined). Additionally, a non-IID "
            "Federated Averaging (FedAvg) simulation across three heterogeneous client profiles improved global accuracy from "
            "37.5%–50.0% (local-only baselines) to 99.69% in six communication rounds. Finally, CausalMind AI models lagged "
            "temporal dependencies and Monte Carlo counterfactual interventions (<i>do(X = x)</i>) with human-in-the-loop "
            "validation and automated Pytest/Vitest verification.",
            abstract_st,
        )
    )
    story.append(
        Paragraph(
            "<b><i>Index Terms</i>—</b>Explainable AI, TreeSHAP, Causal Digital Twin, Counterfactual Inference, "
            "Thermal Forecasting, Static Malware Analysis, Federated Learning, Operating System Telemetry.",
            abstract_st,
        )
    )

    # I. Introduction
    story.append(Paragraph("I. INTRODUCTION AND PROBLEM STATEMENT", h1_st))
    story.append(
        Paragraph(
            "End-user diagnostic queries such as <i>“Why is my computer slow?”</i> or <i>“Why is my laptop overheating?”</i> "
            "rarely have a single isolated cause. Memory pressure often induces aggressive pagefile swapping, which saturates "
            "storage I/O queues and inflates disk latency; similarly, sustained compute contention elevates package temperatures "
            "above TjMax thresholds, causing firmware clock throttling that masquerades as general CPU slowness. Standard task "
            "managers display raw utilization numbers without attributing root causes, estimating future thermal trajectories, or "
            "quantifying the expected benefit and side-effect risk of candidate interventions.",
            body_st,
        )
    )
    story.append(
        Paragraph(
            "This capstone project investigates four engineering and research challenges: (1) safely bridging real OS telemetry "
            "to a modern web interface without turning the agent into an arbitrary remote-execution backdoor; (2) proving whether "
            "cross-domain feature fusion (Resource + Thermal + Behavioral Security) outperforms single-domain monitoring; "
            "(3) enforcing strict domain separation in malware analysis so memory-forensic schemas are never misapplied to static "
            "executable uploads; and (4) moving from observational anomaly detection toward causal, counterfactual, and "
            "experimentally validated safe system optimization.",
            body_st,
        )
    )

    # II. Literature Survey & Research Gap
    story.append(Paragraph("II. LITERATURE SURVEY AND RESEARCH GAP ANALYSIS", h1_st))
    story.append(
        Paragraph(
            "Prior research has explored individual facets of system diagnostics and security. Carrier et al. (2022) introduced "
            "CIC-MalMem-2022 to detect obfuscated malware from volatile memory-dump features, demonstrating that behavioural "
            "memory footprints expose packed threats missed by static hashes. Anderson and Roth (2018) released EMBER for "
            "static Windows Portable Executable (PE) classification using section entropy, header flags, and import tables. "
            "In cloud performance debugging, Gan et al. (2021) proposed Sage, leveraging causal Bayesian networks and counterfactual "
            "queries to isolate microservice bottlenecks. Lundberg and Lee (2017) unified additive feature attributions through "
            "SHAP and polynomial-time TreeSHAP, while McMahan et al. (2017) introduced FedAvg for decentralized learning.",
            body_st,
        )
    )
    gap_rows = [
        ["Research Area", "Identified Limitation", "IntelliSys AI / CausalMind Contribution"],
        ["Performance Monitoring", "Single-metric alerts ignore interacting causes", "Cross-domain fusion + TreeSHAP + CausalMind SCM"],
        ["Malware Detection", "Feature-schema mismatch & high-entropy false alarms", "Strict static PE vs process separation + cautious labels"],
        ["Thermal Prediction", "Reactive throttling alerts after overheating occurs", "Multi-horizon (30s/60s/5m) regressors + uncertainty"],
        ["System Optimization", "Cleaners claim speedups without measured verification", "Human-in-the-loop approval + predicted vs actual validation"],
        ["Anomaly Detection", "Opaque anomaly scores without actionable context", "Isolation Forest + Masked AE + NL Investigator citations"],
    ]
    story.append(_styled_table(gap_rows, col_widths=[1.3 * inch, 2.35 * inch, 2.75 * inch], wrap_cells=True))
    story.append(Paragraph("Table I: Research Gap Matrix Connecting Literature Limitations to Proposed Architecture.", caption_st))

    # III. System Architecture
    story.append(Paragraph("III. HYBRID CLIENT-AGENT ARCHITECTURE AND DATA INTEGRITY", h1_st))
    story.append(
        Paragraph(
            "IntelliSys AI implements a four-tier hybrid architecture comprising: (1) a <b>Local Python Agent</b> "
            "(<i>local-agent/agent.py</i>) bound exclusively to <i>127.0.0.1</i> and authenticated via <i>X-Agent-Token</i>; "
            "(2) a <b>FastAPI Backend</b> with 17 normalized SQLAlchemy tables (SQLite default, PostgreSQL-compatible); "
            "(3) an <b>Offline ML & CausalMind Service</b> loading versioned <i>.joblib</i> artifacts; and (4) a <b>React 18 + "
            "TypeScript + Tailwind CSS + Recharts</b> command center streaming 1 Hz updates over WebSockets (<i>/ws/telemetry</i>).",
            body_st,
        )
    )
    story.append(
        Paragraph(
            "<b>Strict Origin Separation & Sensor Honesty:</b> Every telemetry frame, diagnostic session, thermal prediction, "
            "and PDF report explicitly carries a <i>data_origin</i> tag (<i>LIVE</i> or <i>SIMULATION</i>). When running in "
            "LIVE mode, if an OS or motherboard does not expose ACPI thermal zones or fan RPM without elevated vendor drivers, "
            "<i>hardware_monitor.py</i> returns <i>null</i> with a clear availability reason rather than fabricating values. "
            "Critical OS processes (e.g., <i>System</i>, <i>csrss.exe</i>, <i>lsass.exe</i>, <i>svchost.exe</i>, <i>systemd</i>) "
            "are protected from termination, uploaded files are never executed, and every destructive or system-modifying action "
            "requires explicit user confirmation and audit logging.",
            body_st,
        )
    )

    # IV. Methodology
    story.append(Paragraph("IV. METHODOLOGY AND ALGORITHMIC DESIGN", h1_st))
    story.append(Paragraph("A. Weighted System Health Indicator & Cross-Domain Diagnosis", h2_st))
    story.append(
        Paragraph(
            "The live health gauge computes an application-defined diagnostic score (0–100) weighted across CPU pressure (20%), "
            "memory pressure (20%), storage pressure & latency (15%), thermal condition (20%), process anomalies (10%), and "
            "security findings (15%). Missing thermal sensors receive a conservative neutral uncertainty penalty rather than being "
            "treated as healthy. For root-cause classification across 8 operational states (<i>normal</i>, <i>cpu_bottleneck</i>, "
            "<i>ram_pressure</i>, <i>disk_io_bottleneck</i>, <i>thermal_limitation</i>, <i>excessive_background</i>, "
            "<i>suspicious_process</i>, <i>multiple_bottlenecks</i>), an offline-trained XGBoost classifier is paired with an "
            "Isolation Forest trained exclusively on normal samples and exact TreeSHAP attributions via <i>pred_contribs=True</i>.",
            body_st,
        )
    )

    story.append(Paragraph("B. Multi-Horizon Thermal Forecasting & Static Security Analysis", h2_st))
    story.append(
        Paragraph(
            "Thermal regressors (Ridge, Random Forest, XGBoost) are trained using strict chronological 75/25 splits on rolling "
            "temporal features (<i>cpu_temp_c</i>, <i>cpu_percent</i>, <i>gpu_percent</i>, <i>cpu_freq_ratio</i>, lag-1, lag-3, "
            "5-step rolling mean, and 5-step slope) to forecast +30s, +60s, and +5m temperatures alongside residual standard "
            "deviation uncertainty intervals. Independently, the Static File Analyzer calculates SHA-256 digests, Shannon entropy "
            "<i>H(X) = -&#8721; p(x) log2 p(x)</i>, Windows PE section characteristics via <i>pefile</i>, and byte-signature rules "
            "(e.g., EICAR test markers), ensuring entropy alone is never presented as conclusive proof of malware.",
            body_st,
        )
    )

    story.append(Paragraph("C. CausalMind AI, Self-Supervised Learning, and Federated Adaptation", h2_st))
    story.append(
        Paragraph(
            "CausalMind AI constructs a 9-node multivariate temporal causal graph using lagged regression dependency strengths "
            "over the rolling telemetry buffer and explicitly categorizes edges into <i>Observed Correlation</i>, <i>Temporal "
            "Dependency</i>, <i>Causal Hypothesis</i>, and <i>Experimentally Validated</i>. Counterfactual queries "
            "<i>P(Health | do(X = x))</i> are evaluated via 200-draw Monte Carlo Structural Causal Model (SCM) perturbations to "
            "report 90% confidence intervals. A constrained multi-objective optimizer ranks safe interventions by utility, stability, "
            "and reversibility, and the Validation Lab records predicted-vs-actual prediction errors after approved execution. "
            "Additionally, a masked telemetry reconstruction autoencoder (12→16→6→16→12 MLPRegressor) detects unlabeled anomalies, "
            "PSI/KS statistical tests monitor feature drift, and a 3-client non-IID FedAvg simulation evaluates privacy-preserving "
            "collaborative training.",
            body_st,
        )
    )

    # V. Experimental Results
    story.append(Paragraph("V. EXPERIMENTAL SETUP AND VERIFIED RESULTS", h1_st))
    story.append(
        Paragraph(
            "All models were trained offline via <i>ml/train_all.py</i> (fixed seed = 42, zero future leakage) and persisted in "
            "<i>ml/artifacts/training_evaluation_report.json</i>. On the stratified 20% held-out bottleneck test split (<i>N</i> = 640), "
            "XGBoost achieved 100.0% accuracy (0.013 ms/sample inference latency), Random Forest achieved 100.0% (0.1403 ms/sample), "
            "and Static PE classification achieved 100.0% (Random Forest, PR-AUC 1.0) and 99.77% (XGBoost, PR-AUC 1.0).",
            body_st,
        )
    )

    ab_rows = [["Experiment", "Features", "Accuracy", "Precision", "Recall", "Macro F1", "FPR"]]
    for item in rep["bottleneck"]["ablation_study"]:
        ab_rows.append(
            [
                item["experiment"],
                str(item["feature_count"]),
                f"{item['accuracy']:.4f}",
                f"{item['precision']:.4f}",
                f"{item['recall']:.4f}",
                f"{item['f1_score']:.4f}",
                f"{item['false_positive_rate']:.4f}",
            ]
        )
    story.append(_styled_table(ab_rows, col_widths=[2.0 * inch, 0.65 * inch, 0.72 * inch, 0.72 * inch, 0.7 * inch, 0.75 * inch, 0.65 * inch]))
    story.append(Paragraph("Table II: Cross-Domain Ablation Study (XGBoost, Held-Out Test N=640).", caption_st))

    if FIG_ABLATION.exists():
        story.append(Image(str(FIG_ABLATION), width=5.4 * inch, height=2.6 * inch))
        story.append(Paragraph("Fig. 1: Impact of combining Resource, Thermal, and Security telemetry domains.", caption_st))

    # Thermal Table
    th_rows = [["Horizon", "Model", "MAE (°C)", "RMSE (°C)", "R² Score", "Residual Std (°C)"]]
    for h_key, models in rep["thermal"]["horizons"].items():
        for m_name, vals in models.items():
            th_rows.append([h_key, m_name, f"{vals['mae']}", f"{vals['rmse']}", f"{vals['r2']}", f"{vals['residual_std']}"])
    story.append(_styled_table(th_rows, col_widths=[0.8 * inch, 1.45 * inch, 0.9 * inch, 0.95 * inch, 0.95 * inch, 1.15 * inch]))
    story.append(Paragraph("Table III: Chronological Thermal Forecasting Evaluation (N_train=1,751, N_test=584).", caption_st))

    # SSL & Federated
    ssl = rep["self_supervised"]
    fed = rep["federated_learning"]
    story.append(
        Paragraph(
            f"<b>Self-Supervised &amp; Federated Results:</b> The masked reconstruction autoencoder achieved AUROC = "
            f"{ssl['auroc']:.4f}, F1 = {ssl['f1_score']:.4f}, and FPR = {ssl['false_positive_rate']:.4f}, separating normal "
            f"telemetry (mean MSE {ssl['mean_normal_mse']:.4f}) from anomalous states (mean MSE {ssl['mean_anomaly_mse']:.4f}). "
            f"In the non-IID Federated Learning experiment, local-only clients scored 0.3750 (Client A), 0.5000 (Client B), and "
            f"0.3750 (Client C) on the global test set, whereas 6 rounds of FedAvg converged to <b>{fed['fedavg_final_accuracy']:.4f}</b> "
            f"(centralized upper bound: {fed['centralized_accuracy']:.4f}) at 2.438 KB/round parameter exchange.",
            body_st,
        )
    )

    if FIG_FEDAVG.exists():
        story.append(Image(str(FIG_FEDAVG), width=5.4 * inch, height=2.6 * inch))
        story.append(Paragraph("Fig. 2: FedAvg convergence vs centralized and non-IID local-only baselines.", caption_st))

    story.append(
        Paragraph(
            "<b>Automated Software &amp; Integration Verification:</b> The full repository was verified with 10 automated backend/ML/security/"
            "agent integration tests (<i>pytest</i>: 10 passed in 9.66s), 2 frontend schema validation tests (<i>vitest</i>: 2 passed), "
            "and a clean TypeScript + Vite production bundle build.",
            body_st,
        )
    )

    # VI. Limitations & Conclusion
    story.append(Paragraph("VI. LIMITATIONS, SAFETY GUARDRAILS, AND CONCLUSION", h1_st))
    story.append(
        Paragraph(
            "<b>Disclosed Limitations:</b> (1) Long-horizon (+5m) thermal forecasting exhibits higher error (R² = 0.5381, "
            "RMSE = 11.785°C with XGBoost) because unobserved future user workload bursts cannot be known in advance; "
            "(2) offline bottleneck and static PE datasets are physics-coupled synthetic benchmarks generated for reproducible "
            "evaluation, whereas real enterprise deployment requires calibration on field telemetry; (3) parameter averaging in "
            "FedAvg avoids sharing raw telemetry but does not by itself provide formal differential privacy guarantees; and "
            "(4) hardware thermal sensors on some Windows machines require elevated WMI/OEM drivers.",
            body_st,
        )
    )
    story.append(
        Paragraph(
            "<b>Conclusion:</b> IntelliSys AI and CausalMind AI demonstrate an end-to-end, research-driven architecture that unifies "
            "safe OS telemetry collection, cross-domain ML diagnosis, exact TreeSHAP explainability, thermal forecasting, static "
            "and behavioural security analysis, and counterfactual intervention validation in a cohesive capstone platform.",
            body_st,
        )
    )

    # References
    story.append(Paragraph("REFERENCES", h1_st))
    refs = [
        "[1] T. Carrier, P. Victor, A. Tekeoglu, and A. H. Lashkari, “Obfuscated Malware Detection Using Deep Learning and Memory Analysis,” in <i>Proc. ICISSP</i>, 2022.",
        "[2] H. S. Anderson and P. Roth, “EMBER: An Open Dataset for Training Static PE Malware Machine Learning Models,” <i>arXiv preprint arXiv:1804.04637</i>, 2018.",
        "[3] Y. Gan, M. Liang, S. Dev, D. Lo, and C. Delimitrou, “Sage: Practical and Scalable ML-Driven Performance Debugging in Microservices,” in <i>Proc. ACM ASPLOS</i>, 2021.",
        "[4] S. M. Lundberg and S.-I. Lee, “A Unified Approach to Interpreting Model Predictions,” in <i>Advances in Neural Information Processing Systems (NeurIPS)</i>, 2017.",
        "[5] B. McMahan, E. Moore, D. Ramage, S. Hampson, and B. A. y Arcas, “Communication-Efficient Learning of Deep Networks from Decentralized Data,” in <i>Proc. AISTATS</i>, 2017.",
    ]
    for r in refs:
        story.append(Paragraph(r, ref_st))

    doc.build(story)
    print(f"Generated research paper PDF at: {OUT_PDF}")


if __name__ == "__main__":
    build_pdf()
