"""Run the whole Phase 2 pipeline:  python run_all.py"""
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
import etl, eda, baselines  # noqa: E402

print("[1/3] ETL"); etl.main()
print("[2/3] EDA"); eda.main()
print("[3/3] Baselines"); baselines.main()
