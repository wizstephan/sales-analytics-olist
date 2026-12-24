"""Run the whole project with one command:

    python run_pipeline.py            # download -> clean -> load -> dbt build -> analysis -> exports
    python run_pipeline.py --skip-download
    python run_pipeline.py --from-dir path/to/kaggle/csvs
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from olist_analytics import analysis, clean, download, export, load  # noqa: E402
from olist_analytics.config import DBT_DIR, DUCKDB_PATH  # noqa: E402


def run_dbt() -> None:
    """Run `dbt build` (create every model, then run every data test). Stops the pipeline if a test fails.
    dbt runs in its own process so it releases the DuckDB file before the analysis step opens it."""
    dbt = shutil.which("dbt") or str(Path(sys.executable).parent / "dbt")
    env = {**os.environ, "DUCKDB_PATH": str(DUCKDB_PATH), "DO_NOT_TRACK": "1"}
    subprocess.run([dbt, "build", "--project-dir", str(DBT_DIR), "--profiles-dir", str(DBT_DIR)],
                   check=True, env=env)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-download", action="store_true")
    parser.add_argument("--from-dir", type=Path, help="use CSVs you already downloaded (e.g. from Kaggle)")
    args = parser.parse_args()

    steps = [
        ("1/6 Download raw data", None if args.skip_download else lambda: download.download(args.from_dir)),
        ("2/6 Clean with pandas", clean.clean_all),
        ("3/6 Load into DuckDB", load.load_all),
        ("4/6 Build and test dbt models", run_dbt),
        ("5/6 Analysis, forecast and charts", analysis.run),
        ("6/6 Export for Power BI and Streamlit", export.export_all),
    ]
    start = time.time()
    for title, step in steps:
        print(f"\n== {title}")
        if step is None:
            print("  skipped")
            continue
        step()
    print(f"\nDone in {time.time() - start:.0f}s. Open the dashboard with: streamlit run dashboard/app.py")


if __name__ == "__main__":
    main()
