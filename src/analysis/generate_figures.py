"""Generate publication-grade figures in <results_dir>/figures/ for DT081 & Paper 10.1016/j.cose.2024.104082."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

sns.set_theme(style="whitegrid", context="paper", font_scale=1.1)

PALETTE = {
    "lightgbm__baseline": "#1f77b4",
    "lightgbm__calibrated_sigmoid": "#2ca02c",
    "lightgbm__calibrated_isotonic": "#2ca02c",
    "lightgbm__ddm_retrain": "#d62728",
    "rf__baseline": "#ff7f0e",
    "rf__calibrated_sigmoid": "#9467bd",
    "logreg__baseline": "#8c564b",
    "logreg__calibrated_sigmoid": "#e377c2",
}

LABELS = {
    "lightgbm__baseline": "LightGBM (Baseline)",
    "lightgbm__calibrated_sigmoid": "LightGBM (Calibrated)",
    "lightgbm__calibrated_isotonic": "LightGBM (Isotonic)",
    "lightgbm__ddm_retrain": "LightGBM (DDM Retrain)",
    "rf__baseline": "Random Forest (Baseline)",
    "rf__calibrated_sigmoid": "Random Forest (Calibrated)",
    "logreg__baseline": "LogReg L1 (Paper Baseline)",
    "logreg__calibrated_sigmoid": "LogReg L1 (Calibrated)",
}


def plot_temporal_degradation(raw_df: pd.DataFrame, out_dir: Path) -> None:
    """Fig 1: Monthly F1, AUC, TPR@1%FPR, TPR@0.1%FPR across 2018 with 95% CI shading."""
    metrics = [
        ("f1", "F1 Score"),
        ("auc", "ROC-AUC"),
        ("tpr_at_1fpr", "TPR @ 1% FPR"),
        ("tpr_at_01fpr", "TPR @ 0.1% FPR"),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(13, 8.5), sharex=True)
    months = sorted(raw_df["month"].unique())
    x_idx = np.arange(len(months))

    df = raw_df.copy()
    df["cond"] = df["classifier"] + "__" + df["variant"]
    # Plot key conditions clearly
    conds = [c for c in LABELS if c in set(df["cond"])]

    for ax, (col, title) in zip(axes.flat, metrics):
        for cond in conds:
            sub = df[df["cond"] == cond]
            grp = sub.groupby("month")[col].agg(["mean", "std", "count"]).reindex(months)
            mean = grp["mean"].to_numpy()
            ci = 1.96 * (grp["std"].fillna(0).to_numpy() / np.sqrt(np.maximum(grp["count"].to_numpy(), 1)))
            color = PALETTE.get(cond, None)
            ls = "--" if "logreg" in cond or "rf__" in cond else "-"
            ax.plot(x_idx, mean, marker="o", markersize=4, linewidth=1.8, linestyle=ls, color=color, label=LABELS.get(cond, cond))
            ax.fill_between(x_idx, mean - ci, mean + ci, alpha=0.14, color=color)

        ax.set_title(title, fontweight="bold")
        ax.set_ylabel(title)
        ax.set_xticks(x_idx)
        ax.set_xticklabels(months, rotation=45, ha="right", fontsize=8.5)
        ax.grid(True, linestyle=":", alpha=0.6)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3, frameon=True, bbox_to_anchor=(0.5, 0.99))
    fig.suptitle("Temporal Degradation Across EMBER 2018 (Mean ± 95% CI across Seeds)", fontsize=13, fontweight="bold", y=1.03)
    fig.tight_layout(rect=[0, 0, 1, 0.92])
    fig.savefig(out_dir / "fig1_temporal_degradation.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_roc_youden_cost(roc_data: dict, out_dir: Path) -> None:
    """Fig 2: Paper Fig. 8 style ROC curve with Youden's Index & Cost-Weighted Thresholds."""
    # Pick first & last available months
    months = sorted({k.split("__")[-1] for k in roc_data})
    target_months = [months[0], months[-1]] if len(months) >= 2 else months

    fig, axes = plt.subplots(1, len(target_months), figsize=(6.5 * len(target_months), 5.5), squeeze=False)
    for ax, month in zip(axes[0], target_months):
        for clf_name, color, label_prefix in [
            ("lightgbm", "#1f77b4", "LightGBM"),
            ("rf", "#ff7f0e", "Random Forest"),
            ("logreg", "#8c564b", "LogReg L1 (Paper)"),
        ]:
            key = f"{clf_name}__baseline__{month}"
            if key not in roc_data:
                continue
            d = roc_data[key]
            ax.plot(d["fpr"], d["tpr"], color=color, linewidth=2.0, label=f"{label_prefix} (AUC = {d['auc']:.3f})")
            if clf_name == "lightgbm":
                y_pt = d["youden"]
                c_pt = d["cost_weighted"]
                ax.scatter([y_pt["fpr"]], [y_pt["tpr"]], color="#2ca02c", s=65, zorder=5,
                           label=f"Youden's Index Thr = {y_pt['threshold']:.2f}")
                ax.annotate(f"FP={y_pt['fp']}, TP={y_pt['tp']}",
                            xy=(y_pt["fpr"], y_pt["tpr"]),
                            xytext=(min(y_pt["fpr"] + 0.08, 0.65), max(y_pt["tpr"] - 0.08, 0.2)),
                            arrowprops=dict(arrowstyle="->", color="black", lw=0.9), fontsize=8.5, fontweight="bold")
                ax.scatter([c_pt["fpr"]], [c_pt["tpr"]], color="#d62728", s=65, zorder=5,
                           label=f"Cost Weighted Thr = {c_pt['threshold']:.2f}")
                ax.annotate(f"FP={c_pt['fp']}, TP={c_pt['tp']}",
                            xy=(c_pt["fpr"], c_pt["tpr"]),
                            xytext=(min(c_pt["fpr"] + 0.12, 0.65), max(c_pt["tpr"] - 0.15, 0.1)),
                            arrowprops=dict(arrowstyle="->", color="black", lw=0.9), fontsize=8.5, fontweight="bold")

        ax.plot([0, 1], [0, 1], linestyle="--", color="gray", alpha=0.5, linewidth=1.0)
        ax.set_title(f"ROC Curve Analysis — {month}", fontweight="bold")
        ax.set_xlabel("False Positive Rate")
        ax.set_ylabel("True Positive Rate")
        ax.legend(loc="lower right", fontsize=8.5, frameon=True)
        ax.set_xlim(-0.02, 1.02)
        ax.set_ylim(-0.02, 1.02)

    fig.suptitle("ROC Curve & Operating Thresholds (Youden's Index vs. Cost-Weighted)", fontsize=12.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "fig2_roc_youden_cost.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_confusion_matrices(raw_df: pd.DataFrame, out_dir: Path) -> None:
    """Fig 3: Confusion matrices on the final test month (averaged/first seed)."""
    last_month = sorted(raw_df["month"].unique())[-1]
    sub = raw_df[(raw_df["month"] == last_month) & (raw_df["seed"] == raw_df["seed"].min())].copy()
    sub["cond"] = sub["classifier"] + "__" + sub["variant"]
    targets = [c for c in ["lightgbm__baseline", "lightgbm__calibrated_sigmoid", "lightgbm__ddm_retrain", "logreg__baseline"] if c in set(sub["cond"])]
    if not targets:
        return

    fig, axes = plt.subplots(1, len(targets), figsize=(4.2 * len(targets), 3.8), squeeze=False)
    for ax, cond in zip(axes[0], targets):
        row = sub[sub["cond"] == cond].iloc[0]
        cm = np.array([[int(row["tn"]), int(row["fp"])], [int(row["fn"]), int(row["tp"])]])
        sns.heatmap(cm, annot=True, fmt=",d", cmap="Blues", cbar=False, ax=ax,
                    xticklabels=["Benign", "Malware"], yticklabels=["Benign", "Malware"])
        ax.set_title(f"{LABELS.get(cond, cond)}\nF1={row['f1']:.3f}, FNR={row['fnr']:.3f}", fontsize=9.5, fontweight="bold")
        ax.set_xlabel("Predicted")
        ax.set_ylabel("Actual")

    fig.suptitle(f"Confusion Matrices on Final Month ({last_month})", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "fig3_confusion_matrices.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_calibration_reliability(raw_df: pd.DataFrame, roc_data: dict, out_dir: Path) -> None:
    """Fig 4: Reliability diagram + Brier/ECE comparison."""
    months = sorted({k.split("__")[-1] for k in roc_data})
    last_month = months[-1]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8))

    ax1.plot([0, 1], [0, 1], "k--", label="Perfectly Calibrated", alpha=0.6)
    for variant, color, label in [
        ("baseline", "#1f77b4", "LightGBM Uncalibrated"),
        ("calibrated_sigmoid", "#2ca02c", "LightGBM Platt Sigmoid"),
        ("calibrated_isotonic", "#2ca02c", "LightGBM Isotonic"),
    ]:
        key = f"lightgbm__{variant}__{last_month}"
        if key in roc_data:
            cal = roc_data[key]["calibration"]
            ax1.plot(cal["prob_pred"], cal["prob_true"], marker="s", linewidth=2, color=color, label=label)
    ax1.set_title(f"Reliability Diagram ({last_month})", fontweight="bold")
    ax1.set_xlabel("Mean Predicted Probability")
    ax1.set_ylabel("Fraction of Positives (Malware)")
    ax1.legend(loc="upper left", frameon=True)

    df = raw_df.copy()
    df["cond"] = df["classifier"] + "__" + df["variant"]
    cal_df = df.groupby("cond")[["brier", "ece"]].mean().reset_index()
    cal_df["label"] = cal_df["cond"].map(lambda c: LABELS.get(c, c))
    cal_df = cal_df.melt(id_vars="label", value_vars=["brier", "ece"], var_name="Metric", value_name="Score")
    sns.barplot(data=cal_df, x="label", y="Score", hue="Metric", ax=ax2, palette=["#4c72b0", "#dd8452"])
    ax2.set_title("Mean Calibration Error (Lower is Better)", fontweight="bold")
    ax2.set_xlabel("")
    ax2.set_ylabel("Score")
    ax2.tick_params(axis="x", rotation=25)

    fig.tight_layout()
    fig.savefig(out_dir / "fig4_calibration_reliability.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_feature_drift(drift_df: pd.DataFrame, out_dir: Path) -> None:
    """Fig 5: Top drifted features by PSI & monthly PSI trend."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))

    top_feats = drift_df.groupby("feature")["psi"].mean().sort_values(ascending=False).head(15)
    sns.barplot(x=top_feats.values, y=top_feats.index, ax=ax1, color="#d62728")
    ax1.axvline(0.1, color="orange", linestyle="--", linewidth=1.2, label="Moderate Drift (PSI=0.1)")
    ax1.axvline(0.25, color="darkred", linestyle="--", linewidth=1.2, label="Severe Drift (PSI=0.25)")
    ax1.set_title("Top 15 Drifted Features (Mean PSI vs. 2017 Train)", fontweight="bold")
    ax1.set_xlabel("Population Stability Index (PSI)")
    ax1.set_ylabel("Feature")
    ax1.legend(loc="lower right", fontsize=8.5)

    top5 = top_feats.head(5).index.tolist()
    sub = drift_df[drift_df["feature"].isin(top5)].copy()
    months = sorted(sub["month"].unique())
    for feat in top5:
        fsub = sub[sub["feature"] == feat].set_index("month").reindex(months)
        ax2.plot(months, fsub["psi"].to_numpy(), marker="o", linewidth=1.8, label=feat)
    ax2.axhline(0.25, color="darkred", linestyle="--", alpha=0.6, linewidth=1.0)
    ax2.set_title("Monthly PSI Trajectory (Top 5 Drifted Features)", fontweight="bold")
    ax2.set_xlabel("Test Month")
    ax2.set_ylabel("PSI")
    ax2.tick_params(axis="x", rotation=45)
    ax2.legend(loc="upper left", fontsize=8.5, frameon=True)

    fig.tight_layout()
    fig.savefig(out_dir / "fig5_feature_drift_psi.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_shap_importance(shap_df: pd.DataFrame, out_dir: Path) -> None:
    """Fig 6: Top SHAP features comparing train_2017 vs final test month."""
    top15 = shap_df.groupby("feature")["mean_abs_shap"].mean().sort_values(ascending=False).head(15).index.tolist()
    sub = shap_df[shap_df["feature"].isin(top15)].copy()
    fig, ax = plt.subplots(figsize=(9.5, 6))
    sns.barplot(data=sub, y="feature", x="mean_abs_shap", hue="split", order=top15, ax=ax, palette="Set2")
    ax.set_title("Top 15 SHAP Feature Importance (Train 2017 vs. Final 2018 Month)", fontweight="bold")
    ax.set_xlabel("Mean |SHAP value|")
    ax.set_ylabel("EMBER Feature")
    ax.legend(title="Split", loc="lower right", frameon=True)
    fig.tight_layout()
    fig.savefig(out_dir / "fig6_shap_importance.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_family_fnr(fam_df: pd.DataFrame, out_dir: Path) -> None:
    """Fig 7: Error analysis — FNR by avclass malware family."""
    count_col = "total_malware" if "total_malware" in fam_df.columns else "count"
    top_fam = fam_df.sort_values(count_col, ascending=False).head(15).sort_values("fnr", ascending=True)
    fig, ax = plt.subplots(figsize=(9.5, 5.5))
    bars = ax.barh(top_fam["family"], top_fam["fnr"], color="#e74c3c", alpha=0.85)
    for bar, cnt in zip(bars, top_fam[count_col]):
        ax.text(bar.get_width() + 0.01, bar.get_y() + bar.get_height() / 2,
                f"n={cnt}", va="center", fontsize=8.5)
    ax.set_xlim(0, min(1.15, float(top_fam["fnr"].max()) + 0.15))
    ax.set_title("Malware Family Error Analysis (False Negative Rate on Final Month)", fontweight="bold")
    ax.set_xlabel("False Negative Rate (FNR)")
    ax.set_ylabel("Malware Family (avclass)")
    fig.tight_layout()
    fig.savefig(out_dir / "fig7_family_fnr_error.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_cost_latency(raw_df: pd.DataFrame, summary: dict, out_dir: Path) -> None:
    """Fig 8: AUT(F1) vs Training Time & Inference Latency."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.5))

    rows = []
    for key, vals in summary.items():
        rows.append({
            "Model": LABELS.get(key, key),
            "AUT_F1": vals["aut_f1"]["mean"],
            "CI_low": vals["aut_f1"]["mean"] - vals["aut_f1"]["ci_low"],
            "CI_high": vals["aut_f1"]["ci_high"] - vals["aut_f1"]["mean"],
        })
    sdf = pd.DataFrame(rows).sort_values("AUT_F1", ascending=True)
    ax1.barh(sdf["Model"], sdf["AUT_F1"], xerr=[sdf["CI_low"], sdf["CI_high"]], color="#3498db", capsize=4)
    ax1.set_xlim(max(0.0, sdf["AUT_F1"].min() - 0.15), 1.02)
    ax1.set_title("Area Under Time (AUT-F1) with 95% Bootstrap CI", fontweight="bold")
    ax1.set_xlabel("AUT (F1)")

    df = raw_df.copy()
    df["Model"] = (df["classifier"] + "__" + df["variant"]).map(lambda c: LABELS.get(c, c))
    perf = df.groupby("Model")[["train_time_sec", "infer_ms_per_1k"]].mean().reset_index()
    ax2.scatter(perf["train_time_sec"], perf["infer_ms_per_1k"], s=110, color="#9b59b6")
    for _, r in perf.iterrows():
        ax2.annotate(r["Model"], (r["train_time_sec"], r["infer_ms_per_1k"]),
                     xytext=(5, 4), textcoords="offset points", fontsize=8)
    ax2.set_title("Computational Cost: Train Time vs. Inference Latency", fontweight="bold")
    ax2.set_xlabel("Mean Train Time (seconds)")
    ax2.set_ylabel("Inference Latency (ms / 1,000 samples)")

    fig.tight_layout()
    fig.savefig(out_dir / "fig8_cost_latency_summary.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate all DT081 report figures")
    parser.add_argument("--results-dir", type=Path, default=Path("results/full"))
    args = parser.parse_args()

    res_dir = args.results_dir
    fig_dir = res_dir / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)

    raw_df = pd.read_csv(res_dir / "raw_results.csv")
    plot_temporal_degradation(raw_df, fig_dir)
    plot_confusion_matrices(raw_df, fig_dir)

    roc_path = res_dir / "roc_and_calibration.json"
    if roc_path.exists():
        roc_data = json.loads(roc_path.read_text(encoding="utf-8"))
        plot_roc_youden_cost(roc_data, fig_dir)
        plot_calibration_reliability(raw_df, roc_data, fig_dir)

    drift_path = res_dir / "drift_report.csv"
    if drift_path.exists():
        plot_feature_drift(pd.read_csv(drift_path), fig_dir)

    shap_path = res_dir / "shap_top_features.csv"
    if shap_path.exists():
        plot_shap_importance(pd.read_csv(shap_path), fig_dir)

    fam_path = res_dir / "error_analysis_family.csv"
    if fam_path.exists():
        plot_family_fnr(pd.read_csv(fam_path), fig_dir)

    sum_path = res_dir / "summary_with_ci.json"
    if sum_path.exists():
        summary = json.loads(sum_path.read_text(encoding="utf-8"))
        if summary:
            plot_cost_latency(raw_df, summary, fig_dir)

    print(f"Generated figures in {fig_dir}")


if __name__ == "__main__":
    main()
