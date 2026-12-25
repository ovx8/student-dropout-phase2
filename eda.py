"""Exploratory data analysis: figures and tables. Run after etl.py:  python src/eda.py"""
from __future__ import annotations
import json
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
import codebook as cb
from etl import ROOT, read_students
from preprocessing import CLASSES, NUM_S1, NUM_S2, NUM_T0

FIG, TAB = ROOT / "reports/figures", ROOT / "reports/tables"
COLORS = {"Dropout": "#f47230", "Enrolled": "#00b894", "Graduate": "#257de0"}
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
DIVERGING = LinearSegmentedColormap.from_list("d", ["#257de0", "#f2f2f2", "#ec4647"])


def style():
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 10, "axes.titlesize": 11, "axes.titleweight": "bold",
        "axes.titlelocation": "left", "axes.edgecolor": "#bbbbbb", "axes.labelcolor": MUTED, "text.color": INK,
        "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.7, "axes.axisbelow": True,
        "figure.dpi": 100, "savefig.dpi": 200, "savefig.bbox": "tight", "legend.frameon": False})


def save(fig, name):
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / name)
    return fig


def fig_target(df):
    n = df.target.value_counts().reindex(CLASSES)
    fig, ax = plt.subplots(figsize=(6.5, 2.3))
    ax.barh(CLASSES, n, color=[COLORS[c] for c in CLASSES], height=0.6)
    for i, v in enumerate(n):
        ax.text(v + 25, i, f"{v:,}  ({v / len(df):.1%})", va="center")
    ax.invert_yaxis(); ax.set_xlim(0, n.max() * 1.22); ax.grid(axis="y", visible=False)
    ax.set_xlabel("Students"); ax.set_title("Class distribution")
    return save(fig, "fig1_class_distribution.png")


def fig_academic(df):
    d = df[df.no_academic_record == 0]
    fig, axes = plt.subplots(1, 4, figsize=(11, 3.2))
    for ax, (c, t) in zip(axes, [("sem1_approved", "Units approved, sem 1"), ("sem2_approved", "Units approved, sem 2"),
                                 ("sem1_grade", "Mean grade, sem 1"), ("sem2_grade", "Mean grade, sem 2")]):
        bp = ax.boxplot([d.loc[d.target == k, c] for k in CLASSES], patch_artist=True, widths=0.55,
                        medianprops=dict(color=INK, lw=1.6), flierprops=dict(marker="o", ms=2.5, mec="#999999", mfc="none"),
                        whiskerprops=dict(color=MUTED), capprops=dict(color=MUTED))
        for p, k in zip(bp["boxes"], CLASSES):
            p.set(facecolor=COLORS[k], edgecolor="white")
        ax.set_xticks([1, 2, 3], CLASSES); ax.set_title(t, fontsize=10); ax.grid(axis="x", visible=False)
    fig.tight_layout()
    return save(fig, "fig2_academic_by_outcome.png")


def fig_dropout_rates(df):
    base = (df.target == "Dropout").mean()
    age = pd.cut(df.age_at_enrollment, [0, 19, 24, 34, 100], labels=["17-19", "20-24", "25-34", "35+"])
    parts = [("Tuition up to date", df.tuition_up_to_date.map({1: "Yes", 0: "No"}), ["No", "Yes"]),
             ("Debtor", df.debtor.map({1: "Yes", 0: "No"}), ["Yes", "No"]),
             ("Scholarship", df.scholarship_holder.map({1: "Yes", 0: "No"}), ["No", "Yes"]),
             ("Gender", df.gender_male.map({1: "Male", 0: "Female"}), ["Male", "Female"]),
             ("Age at enrolment", age, ["17-19", "20-24", "25-34", "35+"])]
    rows = []
    for name, s, order in parts:
        g = (df.target == "Dropout").groupby(s, observed=True).agg(["mean", "size"])
        rows += [(name, k, g.loc[k, "mean"], int(g.loc[k, "size"])) for k in order]
    t = pd.DataFrame(rows, columns=["factor", "level", "dropout_rate", "students"])
    t.to_csv(TAB / "dropout_rate_by_factor.csv", index=False)
    pos, y, prev = [], 0.0, None
    for f in t.factor:
        y += 0.55 if prev is not None and f != prev else 0
        pos.append(y); y += 1; prev = f
    fig, ax = plt.subplots(figsize=(7.5, 4.6))
    ax.barh(pos, t.dropout_rate * 100, color=COLORS["Dropout"], height=0.7)
    for p, r, n in zip(pos, t.dropout_rate, t.students):
        ax.text(r * 100 + 1, p, f"{r:.0%}  (n={n:,})", va="center", fontsize=9, zorder=4,
                bbox=dict(facecolor="white", edgecolor="none", pad=1.2))
    ax.axvline(base * 100, color=INK, lw=1, ls="--", zorder=3)
    ax.text(base * 100 + 0.8, -0.85, f"all students {base:.0%}", fontsize=9, color=MUTED)
    ax.set_yticks(pos, [f"{a}: {b}" for a, b in zip(t.factor, t.level)])
    ax.set_ylim(max(pos) + 0.6, -1.3); ax.set_xlim(0, 105); ax.grid(axis="y", visible=False)
    ax.set_xlabel("Dropout rate (%)"); ax.set_title("Dropout rate by student group")
    return save(fig, "fig3_dropout_rate_by_group.png")


def fig_corr(df):
    d = df.assign(dropout=(df.target == "Dropout").astype(int))
    cols = ["dropout", "tuition_up_to_date", "debtor", "scholarship_holder", "gender_male", "age_at_enrollment",
            "admission_grade", "previous_qualification_grade", "sem1_enrolled", "sem1_evaluations", "sem1_approved",
            "sem1_grade", "sem2_enrolled", "sem2_evaluations", "sem2_approved", "sem2_grade",
            "unemployment_rate", "inflation_rate", "gdp"]
    num = NUM_T0 + NUM_S1 + NUM_S2 + ["tuition_up_to_date", "debtor", "scholarship_holder", "gender_male",
                                      "displaced", "daytime_attendance", "special_needs", "international"]
    d[num + ["dropout"]].corr(method="spearman").round(3).to_csv(TAB / "correlation_spearman_full.csv")
    r = d[cols].corr(method="spearman")
    labels = [c.replace("_", " ") for c in cols]
    fig, ax = plt.subplots(figsize=(9, 7.8))
    im = ax.imshow(np.ma.masked_where(np.triu(np.ones_like(r, bool)), r), cmap=DIVERGING, vmin=-1, vmax=1)
    for i in range(len(cols)):
        for j in range(i):
            v = r.iloc[i, j]
            ax.text(j, i, f"{v:.2f}".replace("0.", ".", 1), ha="center", va="center", fontsize=7,
                    color="white" if abs(v) > 0.7 else INK)
    ax.set_xticks(range(len(cols) - 1), labels[:-1], rotation=60, ha="right"); ax.set_xlim(-0.5, len(cols) - 1.5)
    ax.set_yticks(range(1, len(cols)), labels[1:]); ax.set_ylim(len(cols) - 0.5, 0.5)
    ax.grid(False); ax.spines[:].set_visible(False); ax.tick_params(length=0)
    fig.colorbar(im, ax=ax, shrink=0.6, label="Spearman correlation"); ax.set_title("Correlation matrix")
    return save(fig, "fig4_correlation_matrix.png")


def fig_distributions(df):
    cols = [("age_at_enrollment", "Age at enrolment"), ("admission_grade", "Admission grade"),
            ("previous_qualification_grade", "Previous qualification grade"), ("sem1_enrolled", "Units enrolled, sem 1"),
            ("sem1_evaluations", "Evaluations, sem 1"), ("sem1_grade", "Mean grade, sem 1"),
            ("sem2_evaluations", "Evaluations, sem 2"), ("sem2_grade", "Mean grade, sem 2")]
    fig, axes = plt.subplots(2, 4, figsize=(11, 5))
    for ax, (c, t) in zip(axes.flat, cols):
        ax.hist(df[c], bins=30, color="#257de0", edgecolor="white", linewidth=0.4)
        ax.set_title(t, fontsize=10); ax.grid(axis="x", visible=False)
    for ax in axes[:, 0]:
        ax.set_ylabel("Students")
    fig.tight_layout()
    return save(fig, "fig5_feature_distributions.png")


def report_versions(df):
    """Compact versions of the distribution and correlation figures for the 4-page report."""
    fig, axes = plt.subplots(1, 4, figsize=(11, 2.5))
    for ax, (c, t) in zip(axes, [("age_at_enrollment", "Age at enrolment"), ("admission_grade", "Admission grade"),
                                 ("sem1_grade", "Mean grade, sem 1"), ("sem2_grade", "Mean grade, sem 2")]):
        ax.hist(df[c], bins=30, color="#257de0", edgecolor="white", linewidth=0.4)
        ax.set_title(t, fontsize=10); ax.grid(axis="x", visible=False)
    axes[0].set_ylabel("Students"); fig.tight_layout(); save(fig, "report_distributions.png"); plt.close(fig)

    cols = ["target_dropout", "tuition_up_to_date", "debtor", "scholarship_holder", "gender_male",
            "age_at_enrollment", "admission_grade", "sem1_enrolled", "sem1_approved", "sem1_grade",
            "sem2_enrolled", "sem2_approved", "sem2_grade", "gdp"]
    r = df.assign(target_dropout=(df.target == "Dropout").astype(int))[cols].corr(method="spearman")
    n, labels = len(cols), ["dropout"] + [c.replace("_", " ") for c in cols[1:]]
    fig, ax = plt.subplots(figsize=(8.4, 4.6))
    im = ax.imshow(np.ma.masked_where(np.triu(np.ones_like(r, bool)), r), cmap=DIVERGING, vmin=-1, vmax=1, aspect="auto")
    for i in range(n):
        for j in range(i):
            ax.text(j, i, f"{r.iloc[i, j]:.2f}", ha="center", va="center", fontsize=8,
                    color="white" if abs(r.iloc[i, j]) > 0.7 else INK)
    ax.set_xticks(range(n - 1), labels[:-1], rotation=35, ha="right"); ax.set_xlim(-0.5, n - 1.5)
    ax.set_yticks(range(1, n), labels[1:]); ax.set_ylim(n - 0.5, 0.5)
    ax.grid(False); ax.spines[:].set_visible(False); ax.tick_params(length=0)
    fig.colorbar(im, ax=ax, shrink=0.8, pad=0.02); save(fig, "report_correlation.png"); plt.close(fig)


def tables(df):
    num = NUM_T0 + NUM_S1 + NUM_S2
    q1, q3 = df[num].quantile(.25), df[num].quantile(.75)
    out = ((df[num] < q1 - 1.5 * (q3 - q1)) | (df[num] > q3 + 1.5 * (q3 - q1)))
    pd.DataFrame({"iqr_outliers": out.sum(), "share": out.mean().round(4), "min": df[num].min(),
                  "p01": df[num].quantile(.01), "p99": df[num].quantile(.99), "max": df[num].max()}
                 ).to_csv(TAB / "outliers_iqr.csv", index_label="feature")
    g = df.assign(course_name=df.course.map(cb.COURSE), dropout=df.target == "Dropout")
    (g.groupby("course_name").agg(students=("dropout", "size"), dropout_rate=("dropout", "mean"),
                                  no_record=("no_academic_record", "sum"))
     .sort_values("dropout_rate", ascending=False).round(4).to_csv(TAB / "dropout_rate_by_course.csv"))
    d = df[df.no_academic_record == 0]
    (d.groupby("target")[["sem1_approved", "sem1_grade", "sem2_approved", "sem2_grade", "age_at_enrollment",
                          "admission_grade"]].median().to_csv(TAB / "medians_by_outcome.csv"))


def main():
    style(); TAB.mkdir(parents=True, exist_ok=True)
    df = read_students()
    figs = [f(df) for f in (fig_target, fig_academic, fig_dropout_rates, fig_corr, fig_distributions)]
    tables(df); report_versions(df)
    print(f"EDA done: {len(figs)} figures in {FIG.relative_to(ROOT)}")
    return figs


if __name__ == "__main__":
    plt.switch_backend("Agg")
    main()
