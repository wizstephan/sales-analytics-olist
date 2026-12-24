"""Step 3 - load the clean Parquet files into a local DuckDB database (schema "raw").

DuckDB is an analytics database that lives in one file, like SQLite but built for
fast SQL on millions of rows. dbt then reads from these raw tables.
"""
import duckdb

from .config import CLEAN_DIR, DUCKDB_PATH, RAW_FILES


def load_all() -> None:
    DUCKDB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(DUCKDB_PATH)) as con:
        con.execute("create schema if not exists raw")
        for table in RAW_FILES:
            path = (CLEAN_DIR / f"{table}.parquet").as_posix()
            con.execute(f"create or replace table raw.{table} as select * from read_parquet('{path}')")
            rows = con.execute(f"select count(*) from raw.{table}").fetchone()[0]
            print(f"  raw.{table:<22} {rows:>9,} rows")


if __name__ == "__main__":
    load_all()
