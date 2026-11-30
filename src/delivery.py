"""Assemble evidence, static figures, native report and study deliverables."""
from __future__ import annotations
import json
from pathlib import Path
from xml.sax.saxutils import escape
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.calibration import calibration_curve
from sklearn.metrics import precision_recall_curve
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from src.utils import ROOT, write_json
from src.warehouse import duckdb_check, read_frame, sqlserver_check, star
from src.powerbi import build_powerbi
from src.documentation import docs, put
from src.study_content import build_content
from src.study import build_study_pdf


def figures() -> None:
    """Render measured plots, explicitly distinct from native Power BI screenshots."""
    predictions = read_frame("test_predictions")
    colours = {"prevalence": "#798894", "logistic": "#17324D", "tree": "#007F86"}
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.3), layout="constrained")
    for model, f in predictions.groupby("model", sort=False):
        precision, recall, _ = precision_recall_curve(f.churn_60d, f.probability)
        axes[0].plot(recall, precision, color=colours[model], label=model, lw=1.6)
        if model != "prevalence":
            observed, predicted = calibration_curve(f.churn_60d, f.probability, n_bins=8, strategy="quantile")
            axes[1].plot(predicted, observed, "o-", color=colours[model], label=model)
    axes[0].set(xlabel="Recall", ylabel="Precision", ylim=(0, .5), title="Untouched temporal test | precision-recall")
    axes[0].legend()
    axes[1].plot([0, .2], [0, .2], "--", color="#798894", label="Perfect calibration")
    axes[1].set(xlabel="Mean predicted probability", ylabel="Observed churn share", title="Calibration | quantile bins", xlim=(0, .2), ylim=(0, .2))
    axes[1].legend()
    for ax in axes:
        ax.grid(alpha=.2)
    fig.suptitle("Synthetic customers | July-August 2026 | no treatment-effect claim", fontsize=12, color="#17324D")
    fig.savefig(ROOT / "reports/figures/model_evaluation.png", dpi=170)
    plt.close(fig)
    f = read_frame("shap_importance").head(12).iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 5.5), layout="constrained")
    labels = f.feature.str.replace("numeric__", "", regex=False).str.replace("category__", "", regex=False)
    ax.barh(labels, f.mean_abs_shap_log_odds, color="#007F86")
    ax.set(xlabel="Mean absolute SHAP contribution (raw log-odds)", title="400 priority candidates | model attribution, not causal influence")
    fig.savefig(ROOT / "reports/figures/shap_candidates.png", dpi=160)
    plt.close(fig)
    r = json.loads((ROOT / "reports/model_results.json").read_text())
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    x = [str(round(s["assumed_save_probability"] * 100)) + "%" for s in r["sensitivity"]]
    axes[0].bar(x, [s["contacts"] for s in r["sensitivity"]], color="#17324D")
    axes[0].set(xlabel="Assumed save probability", ylabel="Proposed contacts", title="Decision sensitivity | current batch")
    axes[1].bar(["Frozen test\nscenario", "Current predicted\nscenario"], [r["test_policy_scenario_value_nzd"], r["current_expected_value_nzd"]], color=["#AD611B", "#007F86"])
    axes[1].axhline(0, color="#17324D", lw=1)
    axes[1].set(ylabel="NZD excluding GST", title="Different cohorts and evidence levels")
    fig.suptitle("Not measured savings | response assumed | no automated rollout", color="#17324D")
    fig.savefig(ROOT / "reports/figures/policy_evidence.png", dpi=160)
    plt.close(fig)
    # A clear schematic, never labelled a Desktop screenshot.
    shapes = json.loads((ROOT / "powerbi/wireframes.json").read_text())
    for page in dict.fromkeys(s["page"] for s in shapes):
        subset = [s for s in shapes if s["page"] == page]
        if page in ["Region detail", "Risk context"]:
            continue
        fig, ax = plt.subplots(figsize=(12.8, 7.2))
        ax.set(xlim=(0, 1280), ylim=(720, 0), title=page + " | layout schematic, not a Desktop screenshot")
        for shape in subset:
            p = shape["position"]
            rect = plt.Rectangle((p["x"], p["y"]), p["width"], p["height"], facecolor="#F1F5F8", edgecolor="#17324D", lw=1)
            ax.add_patch(rect)
            ax.text(p["x"]+10, p["y"]+22, shape["visual"].split("_", 1)[-1] + "\n" + shape["type"], color="#17324D", va="top", fontsize=9)
        ax.axis("off")
        fig.savefig(ROOT / "reports/figures" / ("wireframe_" + page.split(" | ")[0].replace(" ", "_") + ".png"), dpi=110, bbox_inches="tight")
        plt.close(fig)


def brief() -> None:
    """Create a genuinely one-page stakeholder decision brief with adverse evidence."""
    r = json.loads((ROOT / "reports/model_results.json").read_text())
    m = next(x for x in r["test_metrics"] if x["model"] == r["champion"])
    font_dir = Path(matplotlib.get_data_path()) / "fonts/ttf"
    pdfmetrics.registerFont(TTFont("Brief", str(font_dir / "DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont("BriefBold", str(font_dir / "DejaVuSans-Bold.ttf")))
    style = ParagraphStyle("BriefBody", fontName="Brief", fontSize=9.3, leading=13.4, spaceAfter=8, textColor=colors.HexColor("#243347"))
    heading = ParagraphStyle("BriefHeading", parent=style, fontName="BriefBold", fontSize=21, leading=26, spaceAfter=12, textColor=colors.HexColor("#17324D"))
    sub = ParagraphStyle("BriefSub", parent=style, fontName="BriefBold", fontSize=11, leading=15)
    def p(text: str, s=style):
        return Paragraph(escape(text), s)
    target = ROOT / "outputs/project3/Project_3_Stakeholder_Brief.pdf"
    doc = SimpleDocTemplate(str(target), pagesize=(210*mm, 297*mm), leftMargin=18*mm, rightMargin=18*mm, topMargin=16*mm, bottomMargin=16*mm,
        title="NZ energy retention | decision brief", author="Anchit", invariant=1)
    story = [p("NZ energy retention: signal, with limits", heading), p("PROJECT 3  |  SYNTHETIC PORTFOLIO  |  30/11/2026", sub),
        p("Recommendation: do not automate rollout. The model ranks churn risk better than a random baseline, but the frozen retention policy did not demonstrate positive held-out value."),
        p("Evidence for the decision", sub)]
    table = Table([[p("Temporal test AP"), p(f"{m['average_precision']:.4f} vs {m['prevalence']:.4f} prevalence")],
        [p("Eligible top-1,000 lift"), p(f"{m['lift_at_capacity']:.2f}x per-month capacity benchmark")],
        [p("Frozen test policy"), p(f"NZ${r['test_policy_scenario_value_nzd']:,.2f} scenario; {r['test_policy_contacts']} distinct contacts")],
        [p("Current proposal"), p(f"{r['current_selected']} contacts; NZ${r['current_expected_value_nzd']:,.2f} predicted scenario")]], colWidths=[62*mm, 112*mm])
    table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F1F5F8")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 3), ("LINEBELOW", (0, 0), (-1, -1), .4, colors.white)]))
    story += [table, Spacer(1, 4*mm), Image(str(ROOT / "reports/figures/policy_evidence.png"), width=174*mm, height=69.6*mm),
        p("What the numbers assume", sub),
        p("25% chance of saving an otherwise-churning customer; 12 months of synthetic contribution margin; NZ$30 offer plus NZ$4 contact paid per selected customer, excluding GST. Consent, known-notice suppression, a 1,000/month ceiling and a 60-day simulation cooldown apply. No offer has been sent and no response effect has been measured."),
        p("Next decision", sub),
        p("Investigate later-cohort calibration and survivor shift. Before any real campaign, validate lawful/appropriate use, fresh consent, switching protection and contact history. Run a pre-registered randomised pilot with incremental margin, retention, complaints and opt-out outcomes. Keep human review and stop rules."),
        p("Scope: 25,000 fictional customers; public EA statistics are separate national context. AP confidence interval resamples customers, not treatment effects. Native Power BI checks are USER-VERIFIED - pending. Author: Anchit.")]
    doc.build(story)


def build_delivery(sqlserver: bool = False, rebuild_powerbi: bool = False) -> None:
    """Produce all Python-owned deliverables; XLSX authoring is a bundled JS step."""
    frames = star()
    duckdb_check(frames)
    if sqlserver:
        sqlserver_check(frames)
    build_powerbi(frames, rebuild=rebuild_powerbi)
    docs(frames)
    build_content()
    figures()
    build_study_pdf()
    brief()
    r = json.loads((ROOT / "reports/model_results.json").read_text())
    put("models/MODEL_CARD.md", f'''# Model card - churn_v1

Owner: Anchit. Educational synthetic portfolio, version 1.0.0. Selected model: {r['champion']}. Intended use: forecasting existing fictional customers' 60-day departure risk and studying conditional retention scenarios. Not approved for real automated offers, customer disadvantage, credit decisions or essential-service restrictions.

Training ends 31/08/2025; calibration November/December 2025; policy March/April 2026; test July/August 2026; current scoring 31/10/2026. Same customers may recur across dates. Feature whitelist, source hash, seed and sklearn version are in model_manifest.json. Load only the trusted supplied joblib. Refit/calibration changes require a new version and later holdout evidence.

Evaluation and uncertainty: reports/model_results.json. Negative held-out policy scenario value: NZ${r['test_policy_scenario_value_nzd']:,.2f}. This is not proof of commercial benefit. Response is assumed, data synthetic, and no treatment was assigned. No protected-group fairness conclusion is possible from region/tenure slices. SHAP explains raw log-odds in a selected sample; numeric PSI is a monitoring heuristic.

Operational contract: one monthly batch, unique customer/date, required predictor types, eligible flag and margin. Production integration must independently derive current consent/notice suppression, maintain prior contacts and idempotent campaign IDs, log model/version decisions, validate unknown-category rates and support human review/rollback. This local scorer sends nothing.
''')
    write_json(ROOT / "reports/build_assets.json", {"tables": len(frames), "native_powerbi": "USER-VERIFIED - pending", "workbook_authoring": "scripts/build_interview_workbook.mjs"})
