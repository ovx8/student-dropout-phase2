# Early Warning of Student Dropout: Phase 2

Repository: https://github.com/ovx8/student-dropout-phase2

Applied Data Mining (402333), American University of Madaba, Fall 2026/2027. Ayham (ID 2210232).

Cleaned data warehouse, preprocessing pipeline, exploratory analysis and baseline models for predicting
Dropout / Enrolled / Graduate.

## Run

    pip install -r requirements.txt
    python run_all.py

This rebuilds everything below from `data/raw/data.csv` in under a minute. The step-by-step version is
`notebooks/02_phase2_pipeline.ipynb`; in Colab, run its first cell and upload this project's ZIP when asked.

| Path | Contents |
|---|---|
| `data/raw/data.csv` | Source file, unchanged |
| `data/processed/students_clean.csv` | Cleaned table: 4,424 rows, 39 columns |
| `data/warehouse/student_dropout.db` | SQLite: `students`, six `dim_*` look-ups, `data_dictionary`, `v_students_labelled` |
| `data/data_dictionary.csv` | Type, meaning, range and timing of every column |
| `sql/schema.sql` | Table definitions, keys and CHECK rules |
| `src/codebook.py` | Code-to-label look-ups |
| `src/etl.py`, `src/eda.py` | ETL; figures and tables |
| `src/preprocessing.py`, `src/baselines.py` | Leakage-safe pipeline; models and evaluation |
| `reports/` | Figures and result tables |

The 20% test set (seed 42) is deliberately not scored in this phase.

## Data

V. Realinho, M. V. Martins, J. Machado and L. Baptista, "Predict Students' Dropout and Academic Success,"
UCI Machine Learning Repository, dataset 697, CC BY 4.0. https://archive.ics.uci.edu/dataset/697
