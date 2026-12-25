"""ETL: raw UCI CSV -> cleaned CSV + SQLite warehouse + data dictionary.

Run:  python src/etl.py
"""
from __future__ import annotations
import json
import sqlite3
from pathlib import Path
import pandas as pd
import codebook as cb

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/data.csv"
CLEAN = ROOT / "data/processed/students_clean.csv"
DB = ROOT / "data/warehouse/student_dropout.db"
DICTIONARY = ROOT / "data/data_dictionary.csv"
QUALITY = ROOT / "reports/tables/data_quality.json"
PARENT_Q = ["mother_qualification", "father_qualification"]
PARENT_O = ["mother_occupation", "father_occupation"]


def extract(path=RAW) -> pd.DataFrame:
    """The source is ';'-separated, starts with a BOM and has a stray tab in one header."""
    df = pd.read_csv(path, sep=";", encoding="utf-8-sig")
    df.columns = [c.strip() for c in df.columns]
    return df


def transform(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    rename = {src: new for new, (src, *_) in cb.COLUMNS.items()}
    missing = set(rename) - set(raw.columns)
    if missing:
        raise ValueError(f"Source columns not found: {sorted(missing)}")
    df = raw.rename(columns=rename)[list(cb.COLUMNS)].copy()
    df["target"] = df["target"].str.strip()
    q = {"rows_raw": len(df), "explicit_missing": int(df.isna().sum().sum()),
         "duplicate_rows": int(df.duplicated().sum())}
    df = df.drop_duplicates().reset_index(drop=True)

    # Codes that mean "unknown"/"blank" are missing values in disguise.
    for cols, code in ((PARENT_Q, cb.QUALIFICATION_UNKNOWN), (PARENT_O, cb.OCCUPATION_BLANK)):
        for c in cols:
            q[f"hidden_missing_{c}"] = int((df[c] == code).sum())
            df[c] = df[c].astype("Int64").mask(df[c] == code)
    q["rows_with_hidden_missing"] = int(df[PARENT_Q + PARENT_O].isna().any(axis=1).sum())

    # No enrolled units in either semester: the first-year record is absent, not zero.
    df["no_academic_record"] = ((df.sem1_enrolled == 0) & (df.sem2_enrolled == 0)).astype(int)
    empty = df[df.no_academic_record == 1]
    q["no_academic_record"] = len(empty)
    q["no_academic_record_by_course"] = {cb.COURSE[int(k)]: int(v) for k, v in empty.course.value_counts().items()}

    # Consistency rules
    q["approved_gt_enrolled"] = int(((df.sem1_approved > df.sem1_enrolled) | (df.sem2_approved > df.sem2_enrolled)).sum())
    q["grade_zero_but_approved"] = int((((df.sem1_grade == 0) & (df.sem1_approved > 0)) |
                                        ((df.sem2_grade == 0) & (df.sem2_approved > 0))).sum())
    q["international_vs_nationality_mismatch"] = int(((df.nationality != 1).astype(int) != df.international).sum())

    df.insert(0, "student_id", range(1, len(df) + 1))
    df = df[[c for c in df.columns if c != "target"] + ["target"]]
    q["rows_clean"], q["columns_clean"] = df.shape
    return df, q


def build_dictionary(df: pd.DataFrame) -> pd.DataFrame:
    extra = {"student_id": ("(generated)", "Key", "-", "Surrogate key: row number in the source file"),
             "no_academic_record": ("(derived)", "Academic", "end of semester 2",
                                    "1 = no units enrolled in either semester")}
    rows = []
    for c in df.columns:
        src, group, when, desc = {**cb.COLUMNS, **extra}[c]
        kind = "TEXT" if c == "target" else "REAL" if pd.api.types.is_float_dtype(df[c]) else "INTEGER"
        role = {"student_id": "key", "target": "target"}.get(c, "predictor")
        rows.append((c, src, kind, role, group, when, desc, int(df[c].isna().sum()), int(df[c].nunique()),
                     str(df[c].min()), str(df[c].max())))
    return pd.DataFrame(rows, columns=["column_name", "source_name", "sql_type", "role", "feature_group",
                                       "available_at", "description", "n_missing", "n_unique", "min_value", "max_value"])


def load(df: pd.DataFrame, dictionary: pd.DataFrame) -> None:
    for p in (CLEAN, DB, DICTIONARY, QUALITY):
        p.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(CLEAN, index=False)
    dictionary.to_csv(DICTIONARY, index=False)
    con = sqlite3.connect(DB)
    try:
        con.executescript((ROOT / "sql/schema.sql").read_text())
        for table, codes in (("dim_marital_status", cb.MARITAL), ("dim_application_mode", cb.APPLICATION_MODE),
                             ("dim_course", cb.COURSE), ("dim_nationality", cb.NATIONALITY)):
            con.executemany(f"INSERT INTO {table} VALUES (?,?)", codes.items())
        for table, codes in (("dim_qualification", cb.QUALIFICATION), ("dim_occupation", cb.OCCUPATION)):
            con.executemany(f"INSERT INTO {table} VALUES (?,?,?)", [(k, *v) for k, v in codes.items()])
        # Foreign keys and CHECK rules are enforced here: a bad row stops the load.
        df.to_sql("students", con, if_exists="append", index=False)
        dictionary.to_sql("data_dictionary", con, if_exists="append", index=False)
        con.commit()
        assert con.execute("SELECT COUNT(*) FROM students").fetchone()[0] == len(df)
        assert con.execute("SELECT COUNT(*) FROM v_students_labelled").fetchone()[0] == len(df)
        assert not con.execute("PRAGMA foreign_key_check").fetchall()
    finally:
        con.close()


def read_students() -> pd.DataFrame:
    """Read the modelling table back from the warehouse."""
    con = sqlite3.connect(DB)
    try:
        return pd.read_sql("SELECT * FROM students ORDER BY student_id", con)
    finally:
        con.close()


def query(sql: str) -> pd.DataFrame:
    con = sqlite3.connect(DB)
    try:
        return pd.read_sql(sql, con)
    finally:
        con.close()


def main() -> dict:
    df, quality = transform(extract())
    load(df, build_dictionary(df))
    QUALITY.write_text(json.dumps(quality, indent=2))
    print(json.dumps(quality, indent=2))
    return quality


if __name__ == "__main__":
    main()
