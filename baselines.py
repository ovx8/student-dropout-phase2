"""Baseline models: 5-fold CV on the training set, then one score on the validation set.

The test set is split off and saved but NOT scored: it is kept for the final model comparison.
Run after etl.py:  python src/baselines.py
"""
from __future__ import annotations
import json
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, classification_report, confusion_matrix, f1_score,
                             precision_score, recall_score)
from sklearn.model_selection import StratifiedKFold, cross_validate
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier, plot_tree
from eda import COLORS, INK, TAB, save, style
from etl import ROOT, read_students
from preprocessing import CLASSES, SEED, make_preprocessor, split

LEAD = "Logistic Regression"          # highest dropout recall in CV, macro F1 level with the balanced version
FEE_COLUMNS = ("tuition_up_to_date", "debtor")   # the source does not say when these were recorded
DROP = dict(labels=["Dropout"], average="macro", zero_division=0)
METRICS = ("dropout_recall", "dropout_precision", "macro_f1", "accuracy")


def models():
    lr = dict(max_iter=5000, random_state=SEED)
    dt = dict(max_depth=5, min_samples_leaf=20, random_state=SEED)
    return {"Majority class": DummyClassifier(strategy="most_frequent"),
            "Decision Tree": DecisionTreeClassifier(**dt),
            "Decision Tree (balanced)": DecisionTreeClassifier(class_weight="balanced", **dt),
            "Logistic Regression": LogisticRegression(**lr),
            "Logistic Regression (balanced)": LogisticRegression(class_weight="balanced", **lr)}


def pipe(model, stage="sem2", exclude=()):
    return Pipeline([("prep", make_preprocessor(stage, exclude)), ("model", model)])


def score(y, p):
    return {"dropout_recall": recall_score(y, p, **DROP), "dropout_precision": precision_score(y, p, **DROP),
            "macro_f1": f1_score(y, p, average="macro"), "accuracy": accuracy_score(y, p)}


def scorer(estimator, X, y):
    return score(y, estimator.predict(X))


def cv_row(model, X, y, stage="sem2", exclude=()):
    cv = StratifiedKFold(5, shuffle=True, random_state=SEED)
    r = cross_validate(pipe(model, stage, exclude), X, y, cv=cv, scoring=scorer, error_score="raise")
    return {f"cv_{k}{s}": f(r[f"test_{k}"]) for k in METRICS for s, f in (("", np.mean), ("_sd", lambda a: np.std(a, ddof=1)))}


def fig_confusion(cms):
    fig, axes = plt.subplots(1, len(cms), figsize=(4.6 * len(cms), 3.9))
    for ax, (name, cm) in zip(np.atleast_1d(axes), cms.items()):
        share = cm / cm.sum(axis=1, keepdims=True)
        ax.imshow(share, cmap="Blues", vmin=0, vmax=1)
        for i in range(3):
            for j in range(3):
                ax.text(j, i, f"{cm[i, j]}\n{share[i, j]:.0%}", ha="center", va="center",
                        color="white" if share[i, j] > 0.55 else INK)
        ax.set_xticks(range(3), CLASSES); ax.set_yticks(range(3), CLASSES)
        ax.set_xlabel("Predicted"); ax.set_ylabel("Actual"); ax.set_title(name, fontsize=10); ax.grid(False)
        ax.spines[:].set_visible(False); ax.tick_params(length=0)
    fig.tight_layout()
    return save(fig, "fig6_confusion_matrices.png")


def fig_stages(t):
    fig, ax = plt.subplots(figsize=(6.5, 3.3)); x = np.arange(len(t))
    for k, label, c, dy in (("cv_dropout_recall", "Dropout recall", COLORS["Dropout"], 0.02),
                                ("cv_macro_f1", "Macro F1", COLORS["Graduate"], -0.04)):
        ax.errorbar(x, t[k], yerr=t[k + "_sd"], color=c, lw=2, marker="o", ms=7, capsize=3)
        for i, v in enumerate(t[k]):
            ax.text(i - 0.05, v + dy, f"{v:.2f}", fontsize=9, ha="right")
        ax.text(len(t) - 0.93, t[k].iloc[-1], label, va="center", fontsize=10)
    ax.set_xticks(x, t["known"]); ax.set_xlim(-0.35, len(t) - 0.35); ax.set_ylim(0.4, 0.9)
    ax.grid(axis="x", visible=False); ax.set_ylabel("5-fold CV score")
    ax.set_title("Logistic Regression by data available")
    return save(fig, "fig7_score_by_stage.png")


def fig_tree(fitted):
    fig, ax = plt.subplots(figsize=(13, 5.5))
    plot_tree(fitted["model"], max_depth=2, feature_names=list(fitted["prep"].get_feature_names_out()),
              class_names=list(fitted["model"].classes_), filled=False, impurity=False, proportion=True, fontsize=8, ax=ax)
    ax.set_title("Decision Tree, top levels (numeric features are standardised)")
    return save(fig, "fig8_decision_tree.png")


def main():
    style(); TAB.mkdir(parents=True, exist_ok=True)
    X_tr, X_val, X_te, y_tr, y_val, y_te = split(read_students())
    pd.DataFrame({s: y.value_counts().reindex(CLASSES) for s, y in
                  (("train", y_tr), ("validation", y_val), ("test (held back)", y_te))}).to_csv(TAB / "split_sizes.csv")
    rows, cms, fitted, reports = [], {}, {}, {}
    for name, m in models().items():
        f = pipe(m).fit(X_tr, y_tr); p = f.predict(X_val); fitted[name] = f
        rows.append({"model": name, **cv_row(m, X_tr, y_tr), **{f"val_{k}": v for k, v in score(y_val, p).items()}})
        reports[name] = classification_report(y_val, p, output_dict=True, zero_division=0)
        if name.startswith("Logistic"):
            cms[name] = confusion_matrix(y_val, p, labels=CLASSES)
    res = pd.DataFrame(rows).round(4); res.to_csv(TAB / "baseline_results.csv", index=False)
    (TAB / "classification_reports.json").write_text(json.dumps(reports, indent=2))

    st = pd.DataFrame([{"known": k, **cv_row(models()[LEAD], X_tr, y_tr, s)} for s, k in
                       (("enrolment", "Enrolment only"), ("sem1", "+ semester 1"), ("sem2", "+ semester 2"))])
    st.round(4).to_csv(TAB / "score_by_stage.csv", index=False)
    fee = pd.DataFrame([{"features": "all", **cv_row(models()[LEAD], X_tr, y_tr)},
                        {"features": "without fee status", **cv_row(models()[LEAD], X_tr, y_tr, exclude=FEE_COLUMNS)}])
    fee.round(4).to_csv(TAB / "fee_status_check.csv", index=False)

    lr = fitted[LEAD]; i = list(lr["model"].classes_).index("Dropout")
    names = lr["prep"].get_feature_names_out()
    pd.Series(lr["model"].coef_[i], index=names).sort_values(key=abs, ascending=False).round(4).to_csv(
        TAB / "logreg_dropout_coefficients.csv", header=["coefficient"], index_label="feature")
    t = fitted["Decision Tree"]
    pd.Series(t["model"].feature_importances_, index=names).sort_values(ascending=False).round(4).to_csv(
        TAB / "tree_importance.csv", header=["importance"], index_label="feature")
    fig_confusion(cms); fig_stages(st); fig_tree(t)
    print(res[["model", "cv_dropout_recall", "cv_macro_f1", "val_dropout_recall", "val_dropout_precision",
               "val_macro_f1", "val_accuracy"]].to_string(index=False))
    return res, st


if __name__ == "__main__":
    plt.switch_backend("Agg")
    main()
