"""Step 1 - get the 9 raw Olist CSV files into data/raw/.

By default the files come from Olist's own public GitHub repository (no account needed).
You can also point at a folder where you already unzipped the Kaggle download:

    python -m olist_analytics.download --from-dir path/to/folder
"""
from __future__ import annotations

import argparse
import shutil
import urllib.request
from pathlib import Path

from .config import OLIST_BASE_URL, RAW_DIR, RAW_FILES


def download(from_dir: Path | None = None, force: bool = False) -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    for file_name in RAW_FILES.values():
        target = RAW_DIR / file_name
        if target.exists() and not force:
            print(f"  already have {file_name}")
            continue
        if from_dir is not None:
            source = Path(from_dir) / file_name
            if not source.exists():
                raise FileNotFoundError(f"{source} not found. Did you unzip the Kaggle archive there?")
            shutil.copyfile(source, target)
            print(f"  copied {file_name}")
        else:
            url = f"{OLIST_BASE_URL}/{file_name}"
            print(f"  downloading {file_name} ...")
            tmp = target.with_suffix(".part")
            with urllib.request.urlopen(url, timeout=120) as response, open(tmp, "wb") as out:
                shutil.copyfileobj(response, out)
            tmp.replace(target)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--from-dir", type=Path, help="folder that already holds the 9 Olist CSV files")
    parser.add_argument("--force", action="store_true", help="download again even if files exist")
    args = parser.parse_args()
    download(args.from_dir, args.force)


if __name__ == "__main__":
    main()
