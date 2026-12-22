"""Lesson 1: is the archive complete enough to test on? The definitions and rules are those of docs/PLAN.md.

No return is used anywhere in this module.
"""
from __future__ import annotations

import hashlib
import re

import numpy as np
import pandas as pd

from textsignal.reader import read_archive

MIN_STOCKS = 5                           # universe stocks a usable file must mention
WINDOW = 5                               # sessions over which a stock counts as covered
RULES = {"L1a": 0.98, "L1a_year": 0.95, "L1b": 0.95, "L1c": 0.60, "L1d": 0.95}
N_CHECK = 200

ROUTINE = re.compile(
    r"(?i)share cert|duplicate|newspaper|trading window|analysts?|con(?:ference|\.)? call|certificate|compliance"
    r"|shareholders? meeting|general meeting|book closure|record date|address|esop|esos|allotment|investor complaints"
    r"|voting|scrutin|structural digital|code of conduct|board meeting intimation|registrar")


def universe_days(picks: pd.DataFrame, liq: pd.DataFrame, start, end) -> pd.DataFrame:
    """session, stock_id, sel_rank for every day a selected stock is a member and trades."""
    x = liq.loc[liq["member"], ["stock_id", "date"]].merge(picks, on="stock_id")
    x = x[(x["date"] >= x["from"]) & (x["date"] < x["until"]) & x["date"].between(pd.Timestamp(start), pd.Timestamp(end))]
    return x[["date", "stock_id", "sel_rank"]].rename(columns={"date": "session"}).reset_index(drop=True)


def has_content(category: pd.Series, text: pd.Series) -> pd.Series:
    """A crude marker of filings that say something: not a routine category, and at least 12 words after the opening
    formula 'X Limited has informed the Exchange ...'. Descriptive only."""
    rest = text.str.replace(r"(?is)^.{0,160}?\bexchange\b\s*(about|regarding|that|a copy of)?", "", n=1, regex=True)
    return ~category.str.contains(ROUTINE) & (rest.str.split().str.len() >= 12)


def file_table(files: pd.DataFrame, filings: pd.DataFrame, universe: pd.DataFrame, sessions: pd.DatetimeIndex) -> pd.DataFrame:
    """One row per session: whether its file is usable, and if not, why."""
    hits = filings.loc[filings["kind"] == "matched", ["session", "stock_id"]].drop_duplicates()
    n = hits.merge(universe[["session", "stock_id"]], on=["session", "stock_id"]).groupby("session").size()
    assert files["session"].is_unique, "two archives for one session"
    files = files.sort_values("session")
    repeat = files["digest"].ne("") & files["digest"].duplicated()
    files = files.assign(status=files["status"].where(~repeat, "repeats an earlier file"))
    t = files.set_index("session").reindex(sessions)
    t.index.name = "session"
    t["status"] = t["status"].astype(object).where(t["status"].notna(), "archive missing")
    t["universe_stocks"] = n.reindex(sessions).fillna(0).astype(int)
    t["usable"] = (t["status"] == "ok") & (t["universe_stocks"] >= MIN_STOCKS)
    t["reason"] = np.where(t["usable"], "", np.where(t["status"] != "ok", t["status"], "too few stocks"))
    # the session at whose evening the file may first be used: its own, unless it was written on a later date
    written = pd.to_datetime(t["written_at"])
    late = written.notna() & (written.dt.normalize() > t.index)
    # a late file counts from the first session whose close (3:30 pm) comes after the writing
    closes = (sessions + pd.Timedelta(hours=15, minutes=30)).values.astype("datetime64[ns]")
    pos = np.searchsorted(closes, written.fillna(pd.Timestamp("1970-01-02")).values.astype("datetime64[ns]"))
    nxt = pd.Series([sessions[p] if p < len(sessions) else pd.NaT for p in pos], index=t.index)
    t["written_late"] = late
    t["time_unknown"] = (t["status"] == "ok") & (written.isna() | (written.dt.normalize() < t.index))
    t["available"] = pd.Series(sessions, index=t.index).where(~late, nxt)
    return t.reset_index()


def covered(filings: pd.DataFrame, universe: pd.DataFrame, table: pd.DataFrame, window: int = WINDOW) -> pd.DataFrame:
    """universe with two columns: a filing today, and a filing in the last ``window`` sessions.

    Only usable files contribute filings, so a gap lowers coverage instead of hiding."""
    sessions = pd.DatetimeIndex(table["session"])
    pos = pd.Series(np.arange(len(sessions)), index=sessions)
    good = set(table.loc[table["usable"], "session"])
    f = filings.loc[(filings["kind"] == "matched") & filings["session"].isin(good), ["session", "stock_id"]].drop_duplicates()
    f["pos"] = f["session"].map(pos)
    days = {s: np.sort(g.to_numpy()) for s, g in f.groupby("stock_id")["pos"]}
    u = universe.copy()
    p = u["session"].map(pos).to_numpy()
    last = np.full(len(u), -10**6)
    for s, idx in u.groupby("stock_id").indices.items():
        d = days.get(s)
        if d is not None:
            at = np.searchsorted(d, p[idx], side="right") - 1
            last[idx] = np.where(at >= 0, d[np.maximum(at, 0)], -10**6)
    u["today"] = last == p
    u["recent"] = p - last < window
    return u


def verdict(table: pd.DataFrame, filings: pd.DataFrame, cover: pd.DataFrame, wrong: int | None = None,
            top: int = 100, cover_from: int = 2016) -> pd.DataFrame:
    """The four rules of docs/PLAN.md. ``wrong``: errors found in the 200 hand-checked filings, None if not yet done."""
    year = table["session"].dt.year
    by_year = table.groupby(year)["usable"].mean()
    n = filings["kind"].value_counts()
    matched, unmatched = int(n.get("matched", 0)), int(n.get("unmatched", 0))
    c = cover[(cover["sel_rank"] <= top) & (cover["session"].dt.year >= cover_from)]
    daily = c.groupby("session")["recent"].mean()
    cy = daily.groupby(daily.index.year).mean()
    a, b = table["usable"].mean(), matched / max(matched + unmatched, 1)
    rows = [
        ("L1a", "sessions with a usable file", a, RULES["L1a"], a >= RULES["L1a"]),
        ("L1a", f"the same in the worst year ({by_year.idxmin()})", by_year.min(), RULES["L1a_year"], by_year.min() >= RULES["L1a_year"]),
        ("L1b", "filings tied to a stock", b, RULES["L1b"], b >= RULES["L1b"]),
        ("L1c", f"top {top} covered in {WINDOW} sessions, worst year ({cy.idxmin()})", cy.min(), RULES["L1c"], cy.min() >= RULES["L1c"]),
        ("L1d", f"hand-checked filings read correctly, of {N_CHECK}", np.nan if wrong is None else 1 - wrong / N_CHECK, RULES["L1d"],
         None if wrong is None else 1 - wrong / N_CHECK >= RULES["L1d"]),
    ]
    out = pd.DataFrame(rows, columns=["rule", "measure", "value", "needed", "passes"])
    out["result"] = out["passes"].map(lambda p: "pending" if p is None else "PASS" if p else "FAIL")
    return out.drop(columns="passes")


def decision(v: pd.DataFrame) -> str:
    """The consequence fixed in advance for this verdict."""
    failed = set(v.loc[v["result"] == "FAIL", "rule"])
    if failed & {"L1a", "L1c"}:
        return "REJECTED: the project stops here and GDELT is assessed before any return is examined."
    if failed:
        return "REPAIR THE READER, log the attempt in docs/PLAN.md, and rerun."
    if (v["result"] == "pending").any():
        return "PENDING: the hand check decides."
    return "ACCEPTED: the archive may be used for Lesson 2."


def by_year(table: pd.DataFrame, filings: pd.DataFrame, cover: pd.DataFrame, top: int = 100) -> pd.DataFrame:
    """Descriptive summary, one row per year. No verdict."""
    y = table["session"].dt.year
    out = pd.DataFrame({"sessions": table.groupby(y).size(), "usable": table.groupby(y)["usable"].mean(),
                        "written late": table.groupby(y)["written_late"].sum()})
    f = filings[filings["kind"].isin(["matched", "unmatched"])]
    fy = f["session"].dt.year
    out["filings"] = f.groupby(fy).size()
    out["matched"] = (f["kind"] == "matched").groupby(fy).mean()
    out["no category"] = (f["category_how"] == "none").groupby(fy).mean()
    out["missed headers"] = table.groupby(y)["n_suspects"].sum()
    u = cover.merge(filings.loc[filings["kind"] == "matched"].groupby(["session", "stock_id"]).agg(
        n=("text", "size"), content=("content", "max"), words=("words", "median")).reset_index(), on=["session", "stock_id"], how="left")
    t = u[u["sel_rank"] <= top]
    ty = t["session"].dt.year
    out[f"top {top}: filed today"] = t.groupby(ty)["today"].mean()
    out[f"top {top}: in 5 sessions"] = t.groupby(ty)["recent"].mean()
    out[f"top {top}: with content today"] = t["content"].eq(True).groupby(ty).mean()
    out[f"top {top}: median words"] = t.groupby(ty)["words"].median()
    return out.rename_axis("year")


def draw_check(filings: pd.DataFrame, n: int = N_CHECK, seed: int = 20261222) -> pd.DataFrame:
    """``n`` matched filings drawn at random, as nearly as possible in equal numbers from each year."""
    m = filings[filings["kind"] == "matched"].sort_values(["session", "order"])
    years = sorted(m["session"].dt.year.unique())
    rng = np.random.default_rng(seed)
    extra = set(rng.permutation(years)[:n % len(years)])
    parts = [g.iloc[np.sort(rng.choice(len(g), min(len(g), n // len(years) + (y in extra)), replace=False))]
             for y, g in m.groupby(m["session"].dt.year)]
    out = pd.concat(parts, ignore_index=True)
    out.insert(0, "id", np.arange(1, len(out) + 1))
    return out


def attach_raw(sample: pd.DataFrame, find_archive) -> pd.DataFrame:
    """Add the lines of the file as NSE wrote them, and the start of the next record, so that a filing cut short or
    run into its neighbour can be seen."""
    raw, after = [], []
    for r in sample.itertuples():
        rec = read_archive(find_archive(r.session))["records"]
        here = rec[rec["line"] == r.line]
        raw.append(here["raw"].iloc[0] if len(here) else "(not found)")
        nxt = rec[rec["line"] > r.line]
        after.append(nxt["raw"].iloc[0][:90] if len(nxt) else "(end of file)")
    return sample.assign(raw=raw, next_record=after)


def sample_hash(lines) -> str:
    """Six characters that identify a drawn sample, so that answers cannot be applied to another one."""
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()[:6]


def sample_code(check: pd.DataFrame) -> str:
    """The code of a sample of filings as the reader read them."""
    return sample_hash(f"{r.id}|{r.session}|{r.line}|{r.symbol}|{r.category}|{r.text}" for r in check.itertuples())
