"""Turn the daily archives into half-yearly tables of filings, resumably.

Reading some four thousand archives from Google Drive takes a while, so the work is done half a year at a time and
each half-year is saved when it is complete. If Drive goes on failing, the half-year in hand is not saved and
the error is shown; rerun, and it is read again. After a disconnect, a rerun continues where it stopped.

The tables hold announcement text. They stay on the author's Drive and are never committed.
"""
from __future__ import annotations

import os
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

from textsignal.reader import read_archive

READER_VERSION = 2                       # raise after any change to the reader, so that old tables are rebuilt
KEEP = ["session", "order", "line", "company", "symbol", "category", "category_how", "text"]
FILE_COLUMNS = ["session", "status", "written_at", "n_records", "n_fund", "n_suspects", "suspects", "digest"]


def _half(session: pd.Timestamp) -> str:
    return f"{session.year}H{1 if session.month <= 6 else 2}"


def list_archives(pr_dir: Path | str, start, end) -> dict[str, list[Path]]:
    """The daily archives between two dates, by half-year."""
    out: dict[str, list[Path]] = {}
    for p in sorted(Path(pr_dir).glob("*/PR*.zip")):
        if not re.fullmatch(r"PR\d{6}\.zip", p.name):
            continue                     # e.g. "PR150716 (1).zip", a copy made by Drive
        session = pd.to_datetime(p.stem[2:8], format="%d%m%y", errors="coerce")
        if pd.notna(session) and pd.Timestamp(start) <= session <= pd.Timestamp(end):
            out.setdefault(_half(session), []).append(p)
    return dict(sorted(out.items()))


def _save(df: pd.DataFrame, path: Path) -> None:
    tmp = path.with_suffix(".tmp")
    df.to_parquet(tmp, index=False, compression="zstd")
    os.replace(tmp, path)


def _slim(path: Path) -> tuple[pd.DataFrame, dict, list]:
    """Read one archive and keep only what the tables need, so that memory stays low."""
    r = read_archive(path)
    rec = r["records"]
    fund = rec["fund"].astype(bool)
    info = {"session": r["session"], "status": r["status"], "written_at": r["written_at"], "n_records": len(rec),
            "n_fund": int(fund.sum()), "n_suspects": len(r["suspects"]), "suspects": "\n".join(s[:200] for s in r["suspects"][:5]),
            "digest": r["digest"]}
    return rec[~fund].assign(session=r["session"])[KEEP], info, [(s, k) for s, ks in r["series"].items() for k in ks]


def build(pr_dir, out_dir, start, end, workers: int = 8, verbose: bool = True) -> None:
    """Read every archive between two dates into ``out_dir``; half-years already done are skipped."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = out_dir / "manifest.csv"
    done = {}
    if manifest.exists():
        m = pd.read_csv(manifest)
        done = {r.half: (r.archives, r.reader) for r in m.itertuples()}
    for half, paths in list_archives(pr_dir, start, end).items():
        if done.get(half) == (len(paths), READER_VERSION) and (out_dir / f"filings_{half}.parquet").exists():
            continue
        with ThreadPoolExecutor(workers) as pool:
            parts = list(pool.map(_slim, paths))
        filings = pd.concat([p[0] for p in parts], ignore_index=True)
        files = pd.DataFrame([p[1] for p in parts], columns=FILE_COLUMNS)
        files["written_at"] = pd.to_datetime(files["written_at"])
        series = pd.DataFrame(sorted({x for p in parts for x in p[2]}), columns=["symbol", "series"])
        _save(filings, out_dir / f"filings_{half}.parquet")
        _save(files, out_dir / f"files_{half}.parquet")
        _save(series, out_dir / f"series_{half}.parquet")
        done[half] = (len(paths), READER_VERSION)
        tmp = manifest.with_suffix(".tmp")
        pd.DataFrame([(h, a, v) for h, (a, v) in sorted(done.items())], columns=["half", "archives", "reader"]).to_csv(tmp, index=False)
        os.replace(tmp, manifest)
        if verbose:
            print(f"{half}: {len(paths)} archives, {len(filings):,} filings apart from fund notices", flush=True)


def load(out_dir, table: str, columns=None) -> pd.DataFrame:
    """One of 'filings', 'files' or 'series', over all half-years."""
    paths = sorted(Path(out_dir).glob(f"{table}_*.parquet"))
    if not paths:
        raise FileNotFoundError(f"no {table} tables in {out_dir}: run build first")
    df = pd.concat([pd.read_parquet(p, columns=columns) for p in paths], ignore_index=True)
    return df.drop_duplicates(ignore_index=True) if table == "series" else df
