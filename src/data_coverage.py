"""Measure date coverage and file layout of every extracted REFIT csv.

For each raw and clean file: header columns, number of rows, first/last
timestamp (from the Unix timestamp column, read in chunks to keep memory low)
and how many rows go backwards in time. Writes reports/data_coverage.csv.

Usage:
    .venv/bin/python src/data_coverage.py
"""

import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DIRS = {"raw": ROOT / "data" / "raw" / "refit_raw", "clean": ROOT / "data" / "raw" / "refit_clean"}
OUT = ROOT / "reports" / "data_coverage.csv"
CHUNK = 2_000_000


def house_part(name: str) -> tuple[int, str]:
    m = re.search(r"House_?(\d+)(?:_Part(\d))?", name)
    return int(m.group(1)), (f"Part{m.group(2)}" if m.group(2) else "")


def scan(path: Path) -> dict:
    header = path.open().readline().strip()
    n = backwards = 0
    tmin = tmax = None
    prev_last = None
    # Column 1 is the Unix timestamp in both raw and clean files (checked from headers).
    for chunk in pd.read_csv(path, usecols=[1], chunksize=CHUNK):
        ts = chunk.iloc[:, 0].to_numpy()
        n += len(ts)
        d = ts[1:] < ts[:-1]
        backwards += int(d.sum()) + int(prev_last is not None and ts[0] < prev_last)
        prev_last = ts[-1]
        tmin = ts.min() if tmin is None else min(tmin, ts.min())
        tmax = ts.max() if tmax is None else max(tmax, ts.max())
    house, part = house_part(path.name)
    return {
        "house": house,
        "part": part,
        "file": path.name,
        "rows": n,
        "first_utc": pd.to_datetime(tmin, unit="s"),
        "last_utc": pd.to_datetime(tmax, unit="s"),
        "days_span": round((tmax - tmin) / 86400, 1),
        "rows_backwards_in_time": backwards,
        "header": header,
    }


def main() -> None:
    rows = []
    for kind, d in DIRS.items():
        for p in sorted(d.rglob("*.csv")):
            print(f"scanning {kind}/{p.name}", flush=True)
            rows.append({"set": kind, **scan(p)})
    df = pd.DataFrame(rows).sort_values(["set", "house", "part"])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    with pd.option_context("display.width", 200, "display.max_columns", 20):
        print(df.drop(columns="header").to_string(index=False))
    print("\nDistinct headers:")
    for (s, h), g in df.groupby(["set", "header"]):
        print(f"  [{s}] {h}\n      files: {', '.join(g.file)}")
    print(f"\nwrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
