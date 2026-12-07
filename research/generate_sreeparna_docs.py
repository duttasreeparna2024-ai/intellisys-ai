"""Generate full Times New Roman Project Paper PDF and 10-Slide PPT PDF for Sreeparna Dutta."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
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
SHOTS_DIR = ROOT_DIR / "research" / "screenshots"

PAPER_PDF = ROOT_DIR / "research" / "IntelliSys_AI_Project_Paper_Sreeparna_Dutta.pdf"
PPT_PDF = ROOT_DIR / "research" / "IntelliSys_AI_Presentation_10_Slides_Sreeparna_Dutta.pdf"
FIG_AB_TNR = ROOT_DIR / "research" / "fig_ablation_tnr.png"
FIG_FED_TNR = ROOT_DIR / "research" / "fig_fedavg_tnr.png"

# Register genuine Windows Times New Roman TTF fonts
pdfmetrics.registerFont(TTFont("TNR", r"C:\Windows\Fonts\times.ttf"))
pdfmetrics.registerFont(TTFont("TNR-Bold", r"C:\Windows\Fonts\timesbd.ttf"))
pdfmetrics.registerFont(TTFont("TNR-Italic", r"C:\Windows\Fonts\timesi.ttf"))
pdfmetrics.registerFont(TTFont("TNR-BoldItalic", r"C:\Windows\Fonts\timesbi.ttf"))
pdfmetrics.registerFontFamily(
    "TNR",
    normal="TNR",
    bold="TNR-Bold",
    italic="TNR-Italic",
    boldItalic="TNR-BoldItalic",
)


def _build_tnr_figures(rep: dict) -> None:
    plt.rcParams["font.family"] = "Times New Roman"

    ab = rep["bottleneck"]["ablation_study"]
    labels = ["Exp A\nResource", "Exp B\n+Thermal", "Exp C\n+Security", "Exp D\nCombined"]
    accs = [x["accuracy"] * 100 for x in ab]
    f1s = [x["f1_score"] * 100 for x in ab]

    plt.figure(figsize=(6.2, 2.85), dpi=220)
    x = range(len(labels))
    w = 0.35
    plt.bar([i - w / 2 for i in x], accs, width=w, label="Accuracy (%)", color="#0F4C81")
    plt.bar([i + w / 2 for i in x], f1s, width=w, label="Macro F1 (%)", color="#6D28D9")
    plt.ylim(75, 102.5)
    plt.xticks(list(x), labels, fontsize=9)
    plt.ylabel("Score (%)", fontsize=9.5)
    plt.title("Cross-Domain Ablation Study (Held-Out Test N = 640)", fontsize=10.5, fontweight="bold")
    plt.grid(axis="y", linestyle="--", alpha=0.35)
    plt.legend(fontsize=8.5)
    for i, v in enumerate(accs):
        plt.text(i - w / 2, v + 0.45, f"{v:.1f}", ha="center", fontsize=8)
    for i, v in enumerate(f1s):
        plt.text(i + w / 2, v + 0.45, f"{v:.1f}", ha="center", fontsize=8)
    plt.tight_layout()
    plt.savefig(FIG_AB_TNR)
    plt.close()

    fed = rep["federated_learning"]
    rounds = [r["round"] for r in fed["rounds"]]
    g_acc = [r["global_accuracy"] * 100 for r in fed["rounds"]]
    g_f1 = [r["global_f1"] * 100 for r in fed["rounds"]]
    cent = fed["centralized_accuracy"] * 100
    local_avg = sum(c["local_only_accuracy"] for c in fed["clients"]) / len(fed["clients"]) * 100

    plt.figure(figsize=(6.2, 2.85), dpi=220)
    plt.plot(rounds, g_acc, marker="o", linewidth=2, label="FedAvg Global Accuracy (%)", color="#059669")
    plt.plot(rounds, g_f1, marker="s", linewidth=1.8, linestyle="--", label="FedAvg Macro F1 (%)", color="#6D28D9")
    plt.axhline(cent, color="#0284C7", linestyle=":", linewidth=1.5, label=f"Centralized ({cent:.1f}%)")
    plt.axhline(local_avg, color="#DC2626", linestyle="-.", linewidth=1.5, label=f"Local-Only Mean ({local_avg:.1f}%)")
    plt.ylim(30, 105)
    plt.xticks(rounds, [f"Round {r}" for r in rounds], fontsize=9)
    plt.ylabel("Score (%)", fontsize=9.5)
    plt.title("Non-IID Federated Learning (FedAvg) Convergence (3 Clients)", fontsize=10.5, fontweight="bold")
    plt.grid(True, linestyle="--", alpha=0.35)
    plt.legend(fontsize=8, loc="lower right")
    plt.tight_layout()
    plt.savefig(FIG_FED_TNR)
    plt.close()


def _styled_table(rows: list, col_widths=None, wrap_cells: bool = False, font_size: float = 8.5) -> Table:
    if wrap_cells:
        cell_st = ParagraphStyle("TblCell", fontName="TNR", fontSize=font_size, leading=font_size + 2.4, textColor=colors.HexColor("#1E293B"))
        hdr_st = ParagraphStyle("TblHdr", fontName="TNR-Bold", fontSize=font_size + 0.3, leading=font_size + 2.5, textColor=colors.white)
        wrapped = []
        for r_idx, row in enumerate(rows):
            st = hdr_st if r_idx == 0 else cell_st
            wrapped.append([Paragraph(str(c), st) for c in row])
        rows = wrapped
    from reportlab.platypus import KeepTogether
    # Keep Table I and Table III intact without awkward page splits
    tbl = Table(rows, colWidths=col_widths, hAlign="CENTER", repeatRows=1)
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "TNR-Bold"),
                ("FONTNAME", (0, 1), (-1, -1), "TNR"),
                ("FONTSIZE", (0, 0), (-1, -1), font_size),
                ("ALIGN", (1, 1), (-1, -1), "CENTER"),
                ("ALIGN", (0, 0), (0, -1), "LEFT"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("GRID", (0, 0), (-1, -1), 0.45, colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return tbl


def build_paper_pdf(rep: dict) -> None:
    def _on_page(canvas, doc):
        canvas.saveState()
        canvas.setFont("TNR", 8.5)
        canvas.setFillColor(colors.HexColor("#64748B"))
        canvas.drawString(50, 28, "IntelliSys AI & CausalMind AI — Sreeparna Dutta (Dept. of Computer Science - AI & ML)")
        canvas.drawRightString(A4[0] - 50, 28, f"Page {doc.page}")
        canvas.restoreState()

    doc = SimpleDocTemplate(
        str(PAPER_PDF),
        pagesize=A4,
        topMargin=50,
        bottomMargin=48,
        leftMargin=50,
        rightMargin=50,
        title="IntelliSys AI & CausalMind AI — Full Project Research Paper",
        author="Sreeparna Dutta",
    )

    title_st = ParagraphStyle(
        "PaperTitle", fontName="TNR-Bold", fontSize=16.5, leading=21, alignment=TA_CENTER,
        textColor=colors.HexColor("#0F172A"), spaceAfter=8,
    )
    author_st = ParagraphStyle(
        "AuthorLine", fontName="TNR-Bold", fontSize=11.5, alignment=TA_CENTER,
        textColor=colors.HexColor("#0E7490"), spaceAfter=3,
    )
    affil_st = ParagraphStyle(
        "Affiliation", fontName="TNR", fontSize=9.5, leading=13, alignment=TA_CENTER,
        textColor=colors.HexColor("#334155"), spaceAfter=14,
    )
    h1_st = ParagraphStyle(
        "SecH1", fontName="TNR-Bold", fontSize=12, leading=15.5,
        textColor=colors.HexColor("#0F172A"), spaceBefore=11, spaceAfter=5,
    )
    h2_st = ParagraphStyle(
        "SecH2", fontName="TNR-Bold", fontSize=10.5, leading=13.5,
        textColor=colors.HexColor("#0E7490"), spaceBefore=7, spaceAfter=3,
    )
    body_st = ParagraphStyle(
        "Body", fontName="TNR", fontSize=10, leading=14.2, alignment=TA_JUSTIFY,
        textColor=colors.HexColor("#1E293B"), spaceAfter=6,
    )
    abstract_st = ParagraphStyle(
        "AbstractBox", fontName="TNR", fontSize=9.4, leading=13.2, alignment=TA_JUSTIFY,
        textColor=colors.HexColor("#1E293B"), leftIndent=10, rightIndent=10, spaceAfter=8,
    )
    caption_st = ParagraphStyle(
        "Caption", fontName="TNR-Italic", fontSize=8.8, alignment=TA_CENTER,
        textColor=colors.HexColor("#475569"), spaceBefore=3, spaceAfter=10,
    )
    ref_st = ParagraphStyle(
        "RefItem", fontName="TNR", fontSize=9, leading=12.5, alignment=TA_LEFT,
        leftIndent=16, firstLineIndent=-16, spaceAfter=4,
    )

    story = [
        Paragraph(
            "IntelliSys AI &amp; CausalMind AI: Cross-Domain Explainable Computer Health Diagnosis, "
            "Thermal Forecasting, Behavioral Security Analysis, and Counterfactual Digital Twin Optimization",
            title_st,
        ),
        Paragraph("SREEPARNA DUTTA", author_st),
        Paragraph(
            "Department of Computer Science (AI &amp; ML)<br/>"
            "Individual Self-Done Capstone Research Project | IntelliSys AI v2.4.0",
            affil_st,
        ),
        Paragraph(
            "<b>Abstract—</b>Modern personal computers and workstations frequently experience interacting performance "
            "degradations spanning compute saturation, virtual-memory pagefile thrashing, storage I/O queue contention, "
            "thermal throttling, and anomalous background or malicious processes. Traditional task managers report raw "
            "utilization counters and threshold alerts without isolating root causes, distinguishing statistical correlation "
            "from causal mechanisms, or verifying whether remediation actions yield measurable gains. Moreover, web-based "
            "interfaces cannot directly inspect operating-system internals due to browser security sandboxes. To solve these "
            "challenges, this paper presents <b>IntelliSys AI</b> and its research extension <b>CausalMind AI</b>—an "
            "end-to-end, self-designed and implemented full-stack AI/ML diagnostics, predictive analytics, and cybersecurity "
            "platform. A localhost-only, token-authenticated Python collector streams real OS telemetry (CPU, RAM, disk, "
            "network, process trees, and exposed thermal sensors) at 1 Hz over WebSockets to a FastAPI backend and React "
            "observability dashboard, paired with a deterministic 10-scenario simulation lab. Offline-trained XGBoost, "
            "Random Forest, Isolation Forest, Ridge temporal regressors, and a self-supervised masked autoencoder are "
            "integrated with exact TreeSHAP additive attributions. In controlled evaluation (<i>N</i> = 640 held-out test "
            "samples), fusing resource, thermal, and security features increased bottleneck classification accuracy from "
            "84.38% (resource-only) to 99.84% (combined). A 3-client non-IID Federated Averaging (FedAvg) simulation "
            "improved accuracy from 37.5%–50.0% (local-only) to 99.69% in six rounds, while CausalMind AI executes "
            "Monte Carlo counterfactual interventions (<i>do(X = x)</i>) with human-in-the-loop validation.",
            abstract_st,
        ),
        Paragraph(
            "<b><i>Index Terms</i>—</b>Explainable AI, TreeSHAP, Causal Digital Twin, Counterfactual Inference, "
            "Thermal Forecasting, Static Malware Analysis, Federated Learning, Operating System Telemetry.",
            abstract_st,
        ),
        Paragraph("I. INTRODUCTION AND PROBLEM STATEMENT", h1_st),
        Paragraph(
            "Diagnostic questions such as <i>“Why is my computer slow?”</i> or <i>“Why is my laptop overheating?”</i> "
            "almost never arise from a single isolated metric. High RAM pressure forces memory pages into disk swap, "
            "inflating storage latency; sustained CPU contention pushes package temperature past thermal limits, triggering "
            "clock throttling that degrades interactive responsiveness. Existing system monitors report raw utilization "
            "percentages without explaining multi-subsystem interactions, forecasting thermal trends, or validating fixes.",
            body_st,
        ),
        Paragraph(
            "This self-done project addresses four core objectives: (1) building a real-time, authenticated OS telemetry "
            "bridge without exposing an arbitrary shell-execution surface; (2) evaluating cross-domain ML fusion across "
            "Resource, Thermal, and Behavioral Security signals; (3) maintaining strict feature-schema separation in malware "
            "analysis alongside non-executing static inspection; and (4) uniting TreeSHAP explainability with CausalMind AI "
            "counterfactual reasoning and measured before-and-after optimization verification.",
            body_st,
        ),
        Paragraph("II. LITERATURE SURVEY AND RESEARCH GAP ANALYSIS", h1_st),
        Paragraph(
            "Carrier et al. (2022) introduced CIC-MalMem-2022 for detecting obfuscated malware from volatile memory-dump "
            "features, while Anderson and Roth (2018) presented EMBER for static Windows Portable Executable (PE) classification "
            "using entropy and import headers. Gan et al. (2021) proposed Sage for microservice bottleneck root-cause debugging "
            "via causal Bayesian networks and counterfactuals. Lundberg and Lee (2017) formalized SHAP and polynomial-time "
            "TreeSHAP attributions, and McMahan et al. (2017) introduced FedAvg for decentralized learning. Table I summarizes "
            "the research gaps addressed by IntelliSys AI.",
            body_st,
        ),
        _styled_table(
            [
                ["Research Area", "Identified Limitation", "IntelliSys AI / CausalMind Contribution"],
                ["Performance Monitoring", "Single-metric alerts ignore interacting causes", "Cross-domain fusion + TreeSHAP + CausalMind SCM"],
                ["Malware Detection", "Memory vs static schema mismatch & entropy FPs", "Strict domain separation + cautious risk labels"],
                ["Thermal Prediction", "Reactive throttling warnings after overheating", "Multi-horizon (30s/60s/5m) regressors + uncertainty"],
                ["System Optimization", "Cleaners claim speedups without verification", "Human-in-the-loop approval + predicted vs actual validation"],
                ["Anomaly Detection", "Opaque anomaly scores without explanations", "Isolation Forest + Masked AE + NL Investigator citations"],
            ],
            col_widths=[1.35 * inch, 2.35 * inch, 2.75 * inch],
            wrap_cells=True,
            font_size=8.4,
        ),
        Paragraph("Table I: Research Gap Matrix Connecting Existing Literature to Proposed Architecture.", caption_st),
        Paragraph("III. HYBRID ARCHITECTURE, SAFETY GUARDRAILS, AND LIVE INTERFACE", h1_st),
        Paragraph(
            "IntelliSys AI adopts a four-tier architecture: (1) a <b>Real-Time OS Telemetry Collector &amp; Local Agent</b> "
            "(<i>backend/app/services/live_collector.py</i> and standalone <i>local-agent/agent.py</i>) collecting live CPU, "
            "per-core utilization, RAM/Swap, disk throughput, network rates, 35+ active processes, and read-only OS thermal "
            "probes; (2) a <b>FastAPI Backend</b> backed by 17 normalized SQLAlchemy tables (SQLite default, PostgreSQL-ready); "
            "(3) an <b>Offline ML &amp; CausalMind Engine</b> loading versioned <i>.joblib</i> models; and (4) a single-origin "
            "<b>React 18 + TypeScript + Tailwind CSS + Recharts</b> web dashboard receiving 1 Hz WebSocket updates.",
            body_st,
        ),
        Paragraph(
            "<b>Origin Separation &amp; Sensor Honesty:</b> Every telemetry frame and report explicitly separates <i>LIVE</i> "
            "hardware data from <i>SIMULATION</i> data. When an OS hardware sensor (such as ACPI thermal zone or fan RPM) is "
            "unexposed without OEM kernel drivers, the platform returns <i>null</i> and reports unavailability rather than "
            "fabricating temperatures. Critical OS processes (<i>System</i>, <i>svchost.exe</i>, <i>lsass.exe</i>, etc.) are "
            "protected from termination, uploaded files are never executed, and every sensitive action requires confirmation.",
            body_st,
        ),
        Image(str(SHOTS_DIR / "01_command_center.png"), width=5.9 * inch, height=3.68 * inch),
        Paragraph("Fig. 1: Live Website Demo — Command Center streaming 1 Hz real hardware telemetry, AI Health Gauge, and KPI sparklines.", caption_st),
        Image(str(SHOTS_DIR / "05_process_inspector.png"), width=5.9 * inch, height=3.68 * inch),
        Paragraph("Fig. 2: Live Website Demo — Real-Time Process &amp; Hardware Inspector displaying active OS PIDs, CPU %, memory, and protected-process locks.", caption_st),
        Paragraph("IV. METHODOLOGY AND MATHEMATICAL FORMULATION", h1_st),
        Paragraph("A. Weighted System Health Indicator &amp; Exact TreeSHAP Diagnosis", h2_st),
        Paragraph(
            "The diagnostic health indicator (0–100) aggregates weighted penalties across CPU pressure (20%), RAM pressure "
            "(20%), storage pressure &amp; latency (15%), thermal condition (20%), process anomalies (10%), and security "
            "findings (15%), applying a neutral uncertainty penalty when thermal sensors are unexposed. An offline-trained "
            "8-class XGBoost classifier is combined with an Isolation Forest (trained on normal states only) and exact TreeSHAP "
            "(<i>pred_contribs=True</i>) to attribute each bottleneck prediction back to measured features.",
            body_st,
        ),
        Paragraph("B. Multi-Horizon Thermal Forecasting &amp; Zero-Execution Static Security", h2_st),
        Paragraph(
            "Ridge, Random Forest, and XGBoost thermal regressors are trained on strict chronological 75/25 splits using "
            "rolling temporal features (current temp, CPU %, GPU %, frequency ratio, lag-1, lag-3, 5-step mean, and slope) "
            "to predict +30s, +60s, and +5m temperatures alongside residual standard deviation uncertainty intervals. Separately, "
            "the Static Upload Analyzer computes SHA-256 hashes, Shannon entropy <i>H(X) = -&#8721; p(x) log2 p(x)</i>, Windows PE "
            "section characteristics via <i>pefile</i>, and byte signatures without ever executing submitted files.",
            body_st,
        ),
        Image(str(SHOTS_DIR / "04_thermal.png"), width=5.7 * inch, height=3.56 * inch),
        Paragraph("Fig. 3: Live Website Demo — Thermal Intelligence module demonstrating honest null-sensor disclosure alongside chronological benchmarks.", caption_st),
        Paragraph("C. CausalMind AI Counterfactual Digital Twin, Self-Supervised AE, and FedAvg", h2_st),
        Paragraph(
            "CausalMind AI constructs a 9-node temporal causal graph distinguishing <i>Observed Correlation</i>, <i>Temporal "
            "Dependency</i>, <i>Causal Hypothesis</i>, and <i>Experimentally Validated</i> links. Counterfactual interventions "
            "<i>P(Health | do(X = x))</i> are simulated using 200-draw Monte Carlo Structural Causal Model (SCM) perturbations "
            "with 90% confidence intervals. A constrained multi-objective optimizer ranks safe actions, and the Validation Lab "
            "measures post-intervention prediction errors. Additionally, a masked reconstruction autoencoder (12→16→6→16→12), "
            "PSI/KS drift tests, and a 3-client non-IID FedAvg experiment are integrated into the ML Research Lab.",
            body_st,
        ),
        Image(str(SHOTS_DIR / "02_causalmind_twin.png"), width=5.7 * inch, height=3.56 * inch),
        Paragraph("Fig. 4: Live Website Demo — CausalMind AI Counterfactual Causal Digital Twin Graph and Multi-Objective Safe Optimizer.", caption_st),
        Paragraph("V. EXPERIMENTAL RESULTS AND VERIFICATION", h1_st),
        Paragraph(
            "All models were trained offline via <i>ml/train_all.py</i> (seed = 42, leakage-free splits). On the stratified "
            "20% bottleneck test split (<i>N</i> = 640), XGBoost and Random Forest achieved 100.0% accuracy (0.013 ms and "
            "0.1403 ms per sample), while Static PE classification achieved 100.0% (Random Forest) and 99.77% (XGBoost). "
            "Table II and Fig. 5 demonstrate that combining Resource, Thermal, and Security domains improves cross-domain "
            "diagnostic accuracy from 84.38% to 99.84%.",
            body_st,
        ),
        _styled_table(
            [
                ["Experiment", "Features", "Accuracy", "Precision", "Recall", "Macro F1", "FPR"],
                *[
                    [
                        item["experiment"],
                        str(item["feature_count"]),
                        f"{item['accuracy']:.4f}",
                        f"{item['precision']:.4f}",
                        f"{item['recall']:.4f}",
                        f"{item['f1_score']:.4f}",
                        f"{item['false_positive_rate']:.4f}",
                    ]
                    for item in rep["bottleneck"]["ablation_study"]
                ],
            ],
            col_widths=[2.05 * inch, 0.65 * inch, 0.72 * inch, 0.72 * inch, 0.7 * inch, 0.75 * inch, 0.65 * inch],
            font_size=8.3,
        ),
        Paragraph("Table II: Cross-Domain Ablation Study (XGBoost, Stratified Held-Out Test Split N = 640).", caption_st),
        Image(str(FIG_AB_TNR), width=5.2 * inch, height=2.38 * inch),
        Paragraph("Fig. 5: Cross-domain ablation accuracy and macro F1 improvement from Exp A to Exp D.", caption_st),
        Image(str(SHOTS_DIR / "03_ml_research.png"), width=5.7 * inch, height=3.56 * inch),
        Paragraph("Fig. 6: Live Website Demo — ML Research Lab displaying classifier benchmarks, 8×8 confusion matrix, and static PE evaluation.", caption_st),
        PageBreak(),
        _styled_table(
            [
                ["Horizon", "Model", "MAE (°C)", "RMSE (°C)", "R² Score", "Residual Std (°C)"],
                *[
                    [h_key, m_name, f"{vals['mae']}", f"{vals['rmse']}", f"{vals['r2']}", f"{vals['residual_std']}"]
                    for h_key, models in rep["thermal"]["horizons"].items()
                    for m_name, vals in models.items()
                ],
            ],
            col_widths=[0.8 * inch, 1.45 * inch, 0.9 * inch, 0.95 * inch, 0.95 * inch, 1.15 * inch],
            font_size=8.3,
        ),
        Paragraph("Table III: Chronological Thermal Forecasting Evaluation (N_train = 1,751, N_test = 584).", caption_st),
        Paragraph(
            f"<b>Self-Supervised, Federated &amp; Software Verification Results:</b> The masked reconstruction autoencoder "
            f"achieved AUROC = {rep['self_supervised']['auroc']:.4f} and F1 = {rep['self_supervised']['f1_score']:.4f} "
            f"(normal MSE {rep['self_supervised']['mean_normal_mse']:.4f} vs anomaly MSE {rep['self_supervised']['mean_anomaly_mse']:.4f}). "
            f"In non-IID Federated Learning, local-only clients achieved 0.3750–0.5000 on global test data, whereas 6 rounds "
            f"of FedAvg converged to <b>{rep['federated_learning']['fedavg_final_accuracy']:.4f}</b> (2.438 KB/round). "
            f"Full-stack verification passed 10 Pytest integration/security tests, 2 Vitest schema tests, and a clean production build.",
            body_st,
        ),
        Image(str(FIG_FED_TNR), width=4.6 * inch, height=2.05 * inch),
        Paragraph("Fig. 7: Non-IID Federated Averaging (FedAvg) convergence across 6 communication rounds.", caption_st),
        Paragraph("VI. LIMITATIONS AND CONCLUSION", h1_st),
        Paragraph(
            "<b>Disclosed Limitations:</b> (1) 5-minute thermal forecasting has higher uncertainty (RMSE 11.785°C) due to "
            "unobserved future user bursts; (2) offline datasets are deterministic physics-coupled benchmarks; (3) FedAvg "
            "omits formal differential privacy noise in the baseline; and (4) some host thermal sensors require OEM/admin drivers. "
            "<b>Conclusion:</b> Designed and developed independently by <b>Sreeparna Dutta</b>, IntelliSys AI &amp; CausalMind AI "
            "demonstrate a complete, explainable, and safety-aware platform uniting live OS observability with counterfactual causal AI.",
            body_st,
        ),
        Paragraph("REFERENCES", h1_st),
        Paragraph("[1] T. Carrier, P. Victor, A. Tekeoglu, and A. H. Lashkari, “Obfuscated Malware Detection Using Deep Learning and Memory Analysis,” in <i>Proc. ICISSP</i>, 2022.", ref_st),
        Paragraph("[2] H. S. Anderson and P. Roth, “EMBER: An Open Dataset for Training Static PE Malware Machine Learning Models,” <i>arXiv preprint arXiv:1804.04637</i>, 2018.", ref_st),
        Paragraph("[3] Y. Gan, M. Liang, S. Dev, D. Lo, and C. Delimitrou, “Sage: Practical and Scalable ML-Driven Performance Debugging in Microservices,” in <i>Proc. ACM ASPLOS</i>, 2021.", ref_st),
        Paragraph("[4] S. M. Lundberg and S.-I. Lee, “A Unified Approach to Interpreting Model Predictions,” in <i>Advances in Neural Information Processing Systems (NeurIPS)</i>, 2017.", ref_st),
        Paragraph("[5] B. McMahan, E. Moore, D. Ramage, S. Hampson, and B. A. y Arcas, “Communication-Efficient Learning of Deep Networks from Decentralized Data,” in <i>Proc. AISTATS</i>, 2017.", ref_st),
    ]

    doc.build(story, onFirstPage=_on_page, onLaterPages=_on_page)
    print(f"Generated Paper PDF: {PAPER_PDF}")


def build_10_slide_ppt_pdf(rep: dict) -> None:
    """Create a 16:9 widescreen 10-slide Presentation PDF in Times New Roman."""
    SLIDE_SIZE = (13.333 * inch, 7.5 * inch)

    def _draw_slide_chrome(canvas, doc):
        w, h = SLIDE_SIZE
        canvas.saveState()
        # Clean light-academic executive slide frame with deep navy header accent
        canvas.setFillColor(colors.HexColor("#F8FAFC"))
        canvas.rect(0, 0, w, h, fill=1, stroke=0)
        canvas.setFillColor(colors.HexColor("#070B14"))
        canvas.rect(0, h - 0.88 * inch, w, 0.88 * inch, fill=1, stroke=0)
        canvas.setFillColor(colors.HexColor("#06B6D4"))
        canvas.rect(0, h - 0.92 * inch, w, 0.04 * inch, fill=1, stroke=0)
        # Footer
        canvas.setFillColor(colors.HexColor("#E2E8F0"))
        canvas.rect(0, 0, w, 0.38 * inch, fill=1, stroke=0)
        canvas.setFont("TNR", 9.5)
        canvas.setFillColor(colors.HexColor("#334155"))
        canvas.drawString(0.45 * inch, 0.13 * inch, "IntelliSys AI & CausalMind AI  |  Self-Done Project by SREEPARNA DUTTA (Dept. of Computer Science - AI & ML)")
        canvas.setFont("TNR-Bold", 9.5)
        canvas.drawRightString(w - 0.45 * inch, 0.13 * inch, f"Slide {doc.page} / 10")
        canvas.restoreState()

    doc = SimpleDocTemplate(
        str(PPT_PDF),
        pagesize=SLIDE_SIZE,
        topMargin=0.22 * inch,
        bottomMargin=0.45 * inch,
        leftMargin=0.55 * inch,
        rightMargin=0.55 * inch,
        title="IntelliSys AI — 10-Slide Presentation",
        author="Sreeparna Dutta",
    )

    hdr_st = ParagraphStyle("SlideHdr", fontName="TNR-Bold", fontSize=20, leading=24, textColor=colors.white, spaceAfter=0.25 * inch)
    sub_hdr = ParagraphStyle("SlideSub", fontName="TNR-Italic", fontSize=11, leading=14, textColor=colors.HexColor("#67E8F9"))
    hero_title = ParagraphStyle("HeroT", fontName="TNR-Bold", fontSize=26, leading=32, alignment=TA_CENTER, textColor=colors.HexColor("#0F172A"), spaceAfter=14)
    hero_sub = ParagraphStyle("HeroS", fontName="TNR-Italic", fontSize=14, leading=19, alignment=TA_CENTER, textColor=colors.HexColor("#0E7490"), spaceAfter=22)
    hero_auth = ParagraphStyle("HeroA", fontName="TNR-Bold", fontSize=16, leading=22, alignment=TA_CENTER, textColor=colors.HexColor("#0F172A"), spaceAfter=6)
    hero_dept = ParagraphStyle("HeroD", fontName="TNR", fontSize=13, leading=18, alignment=TA_CENTER, textColor=colors.HexColor("#334155"), spaceAfter=16)

    b_title = ParagraphStyle("BoxT", fontName="TNR-Bold", fontSize=14, leading=18, textColor=colors.HexColor("#0E7490"), spaceAfter=6)
    bullet = ParagraphStyle("Bul", fontName="TNR", fontSize=12.5, leading=18, textColor=colors.HexColor("#1E293B"), leftIndent=14, firstLineIndent=-10, spaceAfter=6)
    cap = ParagraphStyle("SlCap", fontName="TNR-Italic", fontSize=10.5, alignment=TA_CENTER, textColor=colors.HexColor("#475569"), spaceBefore=4)

    def _slide_header(title: str, subtitle: str = "") -> list:
        return [
            Paragraph(title, hdr_st),
            Spacer(1, 0.16 * inch),
            *( [Paragraph(subtitle, ParagraphStyle("SubB", fontName="TNR-Italic", fontSize=11.5, textColor=colors.HexColor("#0E7490"), spaceAfter=8))] if subtitle else [] ),
        ]

    def _card(items: list, width=12.1 * inch, bg="#FFFFFF") -> Table:
        t = Table([[items]], colWidths=[width])
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(bg)),
                    ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#CBD5E1")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("PADDING", (0, 0), (-1, -1), 14),
                ]
            )
        )
        return t

    story = []

    # SLIDE 1: Title Slide
    story.extend(_slide_header("IntelliSys AI & CausalMind AI — Project Presentation"))
    story.append(Spacer(1, 0.55 * inch))
    story.append(
        Paragraph(
            "IntelliSys AI &amp; CausalMind AI:<br/>Explainable Computer Health Diagnosis, Thermal Forecasting,<br/>"
            "Behavioral Security &amp; Counterfactual Digital Twin",
            hero_title,
        )
    )
    story.append(Paragraph("Individual Self-Designed &amp; Full-Stack Implemented Research Project", hero_sub))
    story.append(
        _card(
            [
                Paragraph("Project Done By: SREEPARNA DUTTA", hero_auth),
                Paragraph("Department of Computer Science (AI &amp; ML)", hero_dept),
                Paragraph(
                    "<b>Core Stack:</b> Python 3.14, FastAPI, SQLAlchemy (17 Tables), XGBoost + Exact TreeSHAP, "
                    "Isolation Forest, Scikit-Learn, CausalMind SCM, React 18, TypeScript, Tailwind CSS, WebSockets",
                    ParagraphStyle("Stack", fontName="TNR", fontSize=11.5, leading=16, alignment=TA_CENTER, textColor=colors.HexColor("#1E293B")),
                ),
            ],
            width=10.6 * inch,
            bg="#FFFFFF",
        )
    )
    story.append(PageBreak())

    # SLIDE 2: Problem Statement & Motivation
    story.extend(_slide_header("2. Problem Statement & Motivation", "Why conventional monitoring utilities fall short"))
    left_2 = [
        Paragraph("Key Challenges in Current Systems", b_title),
        Paragraph("• <b>Isolated Threshold Alerts:</b> CPU, RAM, and Disk counters ignore cascading interactions (e.g., RAM pressure causing swap &amp; disk latency spikes).", bullet),
        Paragraph("• <b>Correlation ≠ Causation:</b> Standard dashboards cannot answer <i>“What if we close this process?”</i> or quantify intervention risk.", bullet),
        Paragraph("• <b>Browser Sandbox Barrier:</b> Web apps cannot read OS kernel telemetry directly without a safe, authenticated local bridge.", bullet),
        Paragraph("• <b>Unverified Optimizers:</b> Conventional PC cleaners perform blind actions without before/after measured verification.", bullet),
    ]
    right_2 = [
        Paragraph("IntelliSys AI Solution Lifecycle", b_title),
        Paragraph("• <b>OBSERVE:</b> 1 Hz real-time OS telemetry + safe 10-scenario simulation lab.", bullet),
        Paragraph("• <b>DIAGNOSE &amp; EXPLAIN:</b> 8-class XGBoost + Isolation Forest + Exact TreeSHAP.", bullet),
        Paragraph("• <b>PREDICT:</b> Multi-horizon (+30s, +60s, +5m) thermal forecasting with uncertainty.", bullet),
        Paragraph("• <b>CAUSAL &amp; OPTIMIZE:</b> CausalMind <i>do(X=x)</i> counterfactuals + human-approved fixes.", bullet),
    ]
    row_2 = Table([[_card(left_2, 5.95 * inch), _card(right_2, 5.95 * inch)]], colWidths=[6.1 * inch, 6.1 * inch])
    story.append(row_2)
    story.append(PageBreak())

    # SLIDE 3: Literature Survey & Research Gap
    story.extend(_slide_header("3. Literature Survey & Research Gap Matrix", "Grounded in verified academic benchmarks"))
    story.append(
        _styled_table(
            [
                ["Reference / Domain", "Core Method & Dataset", "Identified Gap", "Our Contribution"],
                ["Carrier et al. (2022) — CIC-MalMem", "Memory-dump ensemble detection", "Memory features incompatible with static file uploads", "Strict static PE vs process feature separation"],
                ["Anderson & Roth (2018) — EMBER", "Static PE LightGBM classification", "High entropy alone triggers benign packed FPs", "SHA-256 + Shannon entropy + pefile + cautious labels"],
                ["Gan et al. (2021) — Sage", "Causal Bayesian microservice debugging", "Cloud RPC focus; lacks single-host thermal/security", "CausalMind SCM over single-host OS telemetry"],
                ["Lundberg & Lee (2017) — SHAP", "Exact TreeSHAP attributions", "Attribution explains model, not physical interventions", "Combine TreeSHAP with Monte Carlo do(X=x)"],
                ["McMahan et al. (2017) — FedAvg", "Decentralized weight averaging", "Raw telemetry stays local; DP limitations", "3-client non-IID FedAvg benchmark + transparent notes"],
            ],
            col_widths=[2.45 * inch, 2.75 * inch, 3.3 * inch, 3.6 * inch],
            wrap_cells=True,
            font_size=10.5,
        )
    )
    story.append(PageBreak())

    # SLIDE 4: System Architecture
    story.extend(_slide_header("4. Hybrid System Architecture & Safety Guardrails", "Localhost-only real-time telemetry with strict LIVE vs SIMULATION isolation"))
    arch_tbl = _styled_table(
        [
            ["Architectural Layer", "Components & Responsibilities", "Security & Integrity Guarantee"],
            ["Tier 1: OS Bridge", "live_collector.py & standalone local-agent/agent.py (psutil + WMI)", "Localhost-only (127.0.0.1); X-Agent-Token auth; null for unexposed sensors"],
            ["Tier 2: FastAPI & DB", "FastAPI REST + 1Hz WebSocket (/ws/telemetry) + 17 SQLAlchemy tables", "Strict LIVE vs SIMULATION tagging; immutable AuditLog"],
            ["Tier 3: AI / CausalMind", "XGBoost, TreeSHAP, Isolation Forest, Ridge/RF, Masked AE, Causal SCM", "Offline versioned .joblib artifacts; zero future leakage"],
            ["Tier 4: React Dashboard", "11 interactive modules + Interview Presentation Mode + ReportLab PDF", "Protected OS process locks; confirmation gate on every action"],
        ],
        col_widths=[2.2 * inch, 5.2 * inch, 4.7 * inch],
        wrap_cells=True,
        font_size=11,
    )
    story.append(arch_tbl)
    story.append(Spacer(1, 0.25 * inch))
    story.append(
        _card(
            [
                Paragraph("Key Engineering Highlights (Self-Done Implementation)", b_title),
                Paragraph("• Single-origin production serving (<i>http://127.0.0.1:8000</i>) + multi-stage <i>Dockerfile</i> &amp; <i>render.yaml</i> for instant cloud deployment.", bullet),
                Paragraph("• Natural Language System Investigator drawer grounded strictly in measured SQLite snapshots &amp; telemetry citations.", bullet),
            ],
            width=12.1 * inch,
        )
    )
    story.append(PageBreak())

    # SLIDE 5: Live Website Demo - Command Center & Process Inspector
    story.extend(_slide_header("5. Live Website Demo: Command Center & Process Inspector", "Real-time 1 Hz host telemetry captured directly from the running web app"))
    imgs_5 = Table(
        [
            [
                Image(str(SHOTS_DIR / "01_command_center.png"), width=5.9 * inch, height=3.69 * inch),
                Image(str(SHOTS_DIR / "05_process_inspector.png"), width=5.9 * inch, height=3.69 * inch),
            ],
            [
                Paragraph("Command Center: AI Health Gauge, KPI Sparklines &amp; Live Host Matrix", cap),
                Paragraph("Process Inspector: Real OS PIDs, CPU %, Memory &amp; Protected Locks", cap),
            ],
        ],
        colWidths=[6.1 * inch, 6.1 * inch],
    )
    story.append(imgs_5)
    story.append(PageBreak())

    # SLIDE 6: Root-Cause Diagnostics & Thermal Intelligence
    story.extend(_slide_header("6. Explainable Root-Cause AI & Thermal Intelligence", "Exact TreeSHAP attributions and chronological multi-horizon forecasting"))
    left_6 = [
        Paragraph("8-Class Bottleneck + TreeSHAP Engine", b_title),
        Paragraph("• Classifies Normal, CPU, RAM, Disk I/O, Thermal, Background, Suspicious Process, and Compound bottlenecks.", bullet),
        Paragraph("• Computes exact Shapley values via XGBoost <i>pred_contribs=True</i> + Isolation Forest anomaly screening.", bullet),
        Paragraph("• Chronological Thermal Forecaster (+30s R²=0.9929, +60s R²=0.9767, +5m R²=0.5381 with uncertainty).", bullet),
    ]
    story.append(
        Table(
            [
                [
                    _card(left_6, 5.4 * inch),
                    Image(str(SHOTS_DIR / "04_thermal.png"), width=6.4 * inch, height=4.0 * inch),
                ]
            ],
            colWidths=[5.6 * inch, 6.6 * inch],
        )
    )
    story.append(Paragraph("Live Thermal Intelligence View: Honest SENSOR_UNAVAILABLE handling + chronological test-split table", cap))
    story.append(PageBreak())

    # SLIDE 7: Cybersecurity & Static Malware Scanner
    story.extend(_slide_header("7. AI Malware Scanner, Static Analysis & Quarantine Vault", "Zero-execution static inspection and reversible SHA-256 quarantine"))
    story.append(
        _card(
            [
                Paragraph("Multi-Layer Security Pipeline", b_title),
                Paragraph("• <b>Three Scan Modes:</b> Quick Process Audit, Authorized Directory Scan (bounded with permission-denied reporting), and Deep System Audit.", bullet),
                Paragraph("• <b>Zero-Execution Upload Sandbox:</b> Validates max 10 MB size, prevents path traversal (<i>sanitize_filename</i>), computes SHA-256 &amp; Shannon Entropy <i>H(X) = -&#8721; p(x) log2 p(x)</i>, parses Windows PE sections/APIs via <i>pefile</i>, and matches byte signatures (EICAR, PowerShell markers).", bullet),
                Paragraph("• <b>Domain-Separated ML Classifier:</b> Static PE model (Random Forest 100.0%, XGBoost 99.77%, PR-AUC 1.0) trained exclusively on PE features.", bullet),
                Paragraph("• <b>Reversible Quarantine Vault:</b> Isolates flagged items with confirmation modal and verifies SHA-256 integrity before restoration.", bullet),
            ],
            width=12.1 * inch,
        )
    )
    story.append(PageBreak())

    # SLIDE 8: CausalMind AI Demo
    story.extend(_slide_header("8. CausalMind AI: Counterfactual Causal Digital Twin (Live Demo)", "From correlation monitoring to do(X=x) counterfactuals & safe intervention validation"))
    story.append(
        Table(
            [
                [
                    Image(str(SHOTS_DIR / "02_causalmind_twin.png"), width=7.2 * inch, height=4.5 * inch),
                    _card(
                        [
                            Paragraph("CausalMind Capabilities", b_title),
                            Paragraph("• <b>9-Node Temporal Graph:</b> Distinguishes Correlation vs Temporal Dependency vs Causal Hypothesis vs Validated.", bullet),
                            Paragraph("• <b>Counterfactual Engine:</b> 200-draw Monte Carlo SCM for <i>P(Health | do(X=x))</i> with 90% CIs.", bullet),
                            Paragraph("• <b>Multi-Objective Safe Optimizer:</b> Balances speed gain, stability, and reversibility.", bullet),
                            Paragraph("• <b>Validation Lab:</b> Logs predicted vs actual health deltas &amp; error to SQLite.", bullet),
                        ],
                        4.7 * inch,
                    ),
                ]
            ],
            colWidths=[7.4 * inch, 4.9 * inch],
        )
    )
    story.append(PageBreak())

    # SLIDE 9: Experimental Results
    story.extend(_slide_header("9. Experimental Results: Ablation, Self-Supervised & FedAvg", "Verified metrics from ml/artifacts/training_evaluation_report.json"))
    story.append(
        Table(
            [
                [
                    Image(str(FIG_AB_TNR), width=5.9 * inch, height=2.72 * inch),
                    Image(str(FIG_FED_TNR), width=5.9 * inch, height=2.72 * inch),
                ],
                [
                    Paragraph("Cross-Domain Ablation: Exp A (84.38%) → Exp D Combined (99.84%)", cap),
                    Paragraph("Non-IID FedAvg: 99.69% in 6 rounds vs 37.5%–50.0% Local-Only", cap),
                ],
            ],
            colWidths=[6.1 * inch, 6.1 * inch],
        )
    )
    story.append(Spacer(1, 0.15 * inch))
    story.append(
        _card(
            [
                Paragraph("Additional Verified Metrics: Self-Supervised Masked Autoencoder achieved AUROC = 1.0000, F1 = 0.9917 (Normal MSE 0.5413 vs Anomaly MSE 10.4240); PSI &amp; KS-test monitor live telemetry drift.", ParagraphStyle("S9", fontName="TNR", fontSize=11.5, textColor=colors.HexColor("#1E293B"))),
            ],
            width=12.1 * inch,
        )
    )
    story.append(PageBreak())

    # SLIDE 10: Verification, Limitations & Conclusion
    story.extend(_slide_header("10. Verification, Limitations & Conclusion", "Tested end-to-end and ready for live demonstration"))
    story.append(
        Table(
            [
                [
                    _card(
                        [
                            Paragraph("Automated Software Verification", b_title),
                            Paragraph("• <b>Backend / ML / Security / Agent:</b> 10/10 Pytest cases passed.", bullet),
                            Paragraph("• <b>Frontend Schema &amp; Build:</b> 2/2 Vitest tests + clean Vite build.", bullet),
                            Paragraph("• <b>Disclosed Limitations:</b> 5m thermal horizon carries higher burst uncertainty; baseline FedAvg lacks DP noise; offline datasets are synthetic physics benchmarks.", bullet),
                        ],
                        5.95 * inch,
                    ),
                    _card(
                        [
                            Paragraph("Conclusion &amp; Author Declaration", b_title),
                            Paragraph("• Successfully built a production-grade, real-time AI system health &amp; cybersecurity platform.", bullet),
                            Paragraph("• Unifies live OS observability, TreeSHAP XAI, and CausalMind counterfactuals.", bullet),
                            Paragraph("• <b>Self-Done Project By:</b> SREEPARNA DUTTA<br/>Department of Computer Science (AI &amp; ML).", bullet),
                        ],
                        5.95 * inch,
                    ),
                ]
            ],
            colWidths=[6.1 * inch, 6.1 * inch],
        )
    )
    story.append(Spacer(1, 0.35 * inch))
    story.append(Paragraph("Thank You — Open for Live Demonstration &amp; Questions", ParagraphStyle("TY", fontName="TNR-Bold", fontSize=18, alignment=TA_CENTER, textColor=colors.HexColor("#0E7490"))))

    doc.build(story, onFirstPage=_draw_slide_chrome, onLaterPages=_draw_slide_chrome)
    print(f"Generated 10-Slide PPT PDF: {PPT_PDF}")


def main() -> None:
    rep = json.loads(REPORT_JSON.read_text(encoding="utf-8"))
    _build_tnr_figures(rep)
    build_paper_pdf(rep)
    build_10_slide_ppt_pdf(rep)


if __name__ == "__main__":
    main()
