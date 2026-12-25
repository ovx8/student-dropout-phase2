"""Leakage-safe preprocessing. Everything is fitted on training data only."""
from __future__ import annotations
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
import codebook as cb

SEED = 42
CLASSES = ["Dropout", "Enrolled", "Graduate"]
BINARY = ["daytime_attendance", "displaced", "special_needs", "debtor", "tuition_up_to_date", "gender_male",
          "scholarship_holder", "international"]
NUM_T0 = ["application_order", "previous_qualification_grade", "admission_grade", "age_at_enrollment",
          "unemployment_rate", "inflation_rate", "gdp"]
SEM = ["credited", "enrolled", "evaluations", "approved", "grade", "without_evaluations"]
NUM_S1, NUM_S2 = [f"sem1_{k}" for k in SEM], [f"sem2_{k}" for k in SEM]
CATEGORICAL = ["marital_status", "application_mode", "course", "previous_qualification", "mother_qualification",
               "father_qualification", "mother_occupation", "father_occupation"]
# nationality is dropped: 'international' carries the same split and 97.5% of students are Portuguese.


class CodeGrouper(BaseEstimator, TransformerMixin):
    """Map detailed codes to documented groups; missing values become their own 'Unknown' category."""

    def fit(self, X, y=None):
        self.feature_names_in_ = np.asarray(X.columns, dtype=object)
        self.n_features_in_ = X.shape[1]
        return self

    def transform(self, X):
        out = pd.DataFrame(index=X.index)
        for c in X.columns:
            if "qualification" in c:
                m = {k: v[1] for k, v in cb.QUALIFICATION.items()}
            elif "occupation" in c:
                m = {k: v[1] for k, v in cb.OCCUPATION.items()}
            else:
                m = {"marital_status": cb.MARITAL, "application_mode": cb.APPLICATION_MODE, "course": cb.COURSE}[c]
            out[c] = [m.get(int(v), "Unknown") if pd.notna(v) else "Unknown" for v in X[c]]
        return out.astype(object)

    def get_feature_names_out(self, input_features=None):
        return self.feature_names_in_


class QuantileCapper(BaseEstimator, TransformerMixin):
    """Cap numeric values at the training set's 1st and 99th percentiles."""

    def __init__(self, low=0.01, high=0.99):
        self.low, self.high = low, high

    def fit(self, X, y=None):
        self.feature_names_in_ = np.asarray(X.columns, dtype=object)
        self.n_features_in_ = X.shape[1]
        self.lo_, self.hi_ = X.quantile(self.low), X.quantile(self.high)
        return self

    def transform(self, X):
        return X.astype(float).clip(self.lo_, self.hi_, axis=1)

    def get_feature_names_out(self, input_features=None):
        return self.feature_names_in_


def make_preprocessor(stage: str = "sem2", exclude: tuple = ()) -> ColumnTransformer:
    """stage: 'enrolment', 'sem1' or 'sem2' = how much of the first year is already known."""
    numeric = NUM_T0 + (NUM_S1 if stage in ("sem1", "sem2") else []) + (NUM_S2 if stage == "sem2" else [])
    binary = BINARY + (["no_academic_record"] if stage == "sem2" else [])
    binary = [c for c in binary if c not in exclude]
    return ColumnTransformer([
        ("num", Pipeline([("cap", QuantileCapper()), ("scale", StandardScaler())]), numeric),
        ("bin", "passthrough", binary),
        ("cat", Pipeline([("group", CodeGrouper()),
                          ("onehot", OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=20,
                                                   sparse_output=False))]), CATEGORICAL),
    ], verbose_feature_names_out=False)


def split(df: pd.DataFrame):
    """Stratified 60 / 20 / 20 train / validation / test."""
    X, y = df.drop(columns=["target", "student_id"]), df["target"]
    X_dev, X_test, y_dev, y_test = train_test_split(X, y, test_size=0.20, stratify=y, random_state=SEED)
    X_tr, X_val, y_tr, y_val = train_test_split(X_dev, y_dev, test_size=0.25, stratify=y_dev, random_state=SEED)
    return X_tr, X_val, X_test, y_tr, y_val, y_test
