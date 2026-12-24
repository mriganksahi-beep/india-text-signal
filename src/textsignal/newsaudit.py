"""Lesson 1b: is GDELT a usable source of news about these stocks? Definitions and rules are those of docs/PLAN.md, 2b.

No return is used anywhere in this module.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path

import numpy as np
import pandas as pd

from textsignal import gdelt
from textsignal.audit import sample_hash
from textsignal.names import SAME_COMPANY, Matcher, readable_words

RULES = {"G1": 0.98, "G1_year": 0.95, "G2": 0.60, "G3": 0.90, "G4": 0.80}
CLOSED = {1, 2}                             # attempts whose verdict is recorded in docs/PLAN.md and may not be drawn again
# links (as fingerprints) whose titles were seen while the matching was repaired for the third attempt: never drawn
SEEN_IN_REPAIR = {"27db4dbcbe62ffd5", "4832121751a51dd5", "617797ee392b1832", "d1552371745617b7",
                  "d49f1baf84700663", "e6cd434cd57d1e4c", "f1ffd8415b1b6f94"}
LOW, AROUND, MIN_WORDS, N_CHECK, SEED = 0.25, 41, 4, 200, 20261222


def choose_weeks(sessions: pd.DatetimeIndex, seed: int = SEED) -> pd.DataFrame:
    """One week from each quarter, drawn at random among weeks of at least three sessions that lie in one quarter."""
    s = pd.DataFrame({"session": sessions})
    s["monday"] = s["session"] - pd.to_timedelta(s["session"].dt.weekday, unit="D")
    s["quarter"] = s["session"].dt.to_period("Q")
    w = s[s["session"].dt.weekday < 5].groupby("monday").agg(first=("session", "min"), last=("session", "max"), n=("session", "size"),
                                                             quarters=("quarter", "nunique"), quarter=("quarter", "first")).reset_index()
    w = w[(w["n"] >= 3) & (w["quarters"] == 1)]
    rng = np.random.default_rng(seed)
    rows = [g.iloc[int(rng.integers(len(g)))] for _, g in w.groupby("quarter")]
    return pd.DataFrame(rows)[["quarter", "monday", "first", "last", "n"]].reset_index(drop=True)


def members(universe: pd.DataFrame, week) -> pd.DataFrame:
    """stock_id, sel_rank of the stocks in the universe on the week's last session."""
    return universe.loc[universe["session"] == week.last, ["stock_id", "sel_rank"]].reset_index(drop=True)


def fetch(path: Path, get, query: str = "") -> pd.DataFrame:
    """The table at ``path``, or the result of ``get()``, which is then saved there, so nothing is paid for twice.

    A fingerprint of the query is kept beside the table. If the query has changed since, the run stops rather than reuse
    old data silently or buy new data unasked. An empty answer is saved only for a week in which the daily counts,
    collected separately, also show no article at all: then the source itself was down. Otherwise it is an error."""
    path = Path(path)
    mark, code = path.with_suffix(".query"), hashlib.sha256(query.encode()).hexdigest()[:16]
    if path.exists() and mark.exists():
        if mark.read_text() != code:
            raise RuntimeError(f"{path.name} was collected with a different query. Delete it only if it should be collected again.")
        return pd.read_parquet(path)
    df = get()
    if not len(df):
        if not source_was_down(path):
            raise RuntimeError(f"nothing was found for {path.name}; nothing was saved")
        print(f"{path.stem}: GDELT itself holds no article for this week. It counts as a week without news.")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    df.to_parquet(tmp, index=False)
    os.replace(tmp, path)
    mark.write_text(code)
    return df


def source_was_down(path: Path) -> bool:
    """Do the saved daily counts show no article on any of the seven days of this week's file?"""
    path = Path(path)
    book = path.parent / "counts.parquet"
    if not path.stem.startswith("week_") or not book.exists():
        return False
    monday, c = pd.to_datetime(path.stem[5:], format="%Y%m%d"), pd.read_parquet(book)
    day = pd.to_datetime(c["day"])
    inside = day.between(monday - pd.Timedelta(days=2), monday + pd.Timedelta(days=4))
    covered = day.min() <= monday - pd.Timedelta(days=2) and day.max() >= monday + pd.Timedelta(days=4)
    return bool(covered and c.loc[inside, "articles"].sum() == 0)


def spent(ledger: Path, now=None) -> float:
    """GB recorded this calendar month."""
    if not Path(ledger).exists():
        return 0.0
    d = pd.read_csv(ledger, dtype={"month": str})
    return float(d.loc[d["month"] == f"{now or pd.Timestamp.now():%Y-%m}", "gb"].sum())


def query_frame(client, sql: str, cap_gb: float, columns, ledger: Path) -> pd.DataFrame:
    """Run a query and record its size before it runs, so that a crash cannot hide what was spent."""
    ledger, need = Path(ledger), gdelt.price(client, sql)
    ledger.parent.mkdir(parents=True, exist_ok=True)
    if need <= cap_gb:
        new = not ledger.exists()
        with ledger.open("a") as f:
            f.write(("month,gb\n" if new else "") + f"{pd.Timestamp.now():%Y-%m},{need:.3f}\n")
    return pd.DataFrame(gdelt.run(client, sql, cap_gb), columns=columns)


WEEK_COLUMNS = ["day", "site", "url", "title", "organisations", "tone", "listed"]


def attribute(articles: pd.DataFrame, names: pd.DataFrame, week, stocks: pd.DataFrame, mentions: bool = False) -> pd.DataFrame:
    """One row per article and stock it names: url, stock_id, how, and what a reader would need to check it.

    Only articles that name the stock in their title or link are kept. ``mentions=True`` also keeps those in which GDELT
    merely lists it among the organisations. That was the first attempt, and it failed the hand check (docs/PLAN.md)."""
    m = Matcher(names, week.last, set(stocks["stock_id"]))
    a = articles.drop_duplicates("url")
    rows = []
    for r in a.itertuples():
        title = r.title if isinstance(r.title, str) else ""
        orgs = r.organisations if isinstance(r.organisations, str) else ""
        for sid, how in m.article(title, r.url, orgs, bool(r.listed)).items():
            if how == "mention" and not mentions:
                continue
            rows.append((week.monday, r.day, r.site, r.url, title, orgs, r.tone, bool(r.listed), sid, how))
    out = pd.DataFrame(rows, columns=["monday", "day", "site", "url", "title", "organisations", "tone", "listed", "stock_id", "how"])
    out["monday"] = pd.to_datetime(out["monday"])
    out["stock_id"] = out["stock_id"].astype(stocks["stock_id"].dtype)
    out["words"] = pd.Series([readable_words(t, u) for t, u in zip(out["title"], out["url"])], index=out.index, dtype=int)
    out["readable"] = (out["title"].ne("") | (out["words"] >= MIN_WORDS)).astype(bool)
    return out.merge(stocks, on="stock_id", how="left")


def continuity(counts: pd.DataFrame, sessions: pd.DatetimeIndex) -> pd.DataFrame:
    """One row per session: articles from the listed websites that day, the usual number, and whether it is enough.

    Only the session's own day is counted (8 pm to 8 pm), not the weekend before it, which could hide a gap. A session must
    reach a quarter of the median of the surrounding 41 sessions AND of the whole period: a long outage would otherwise
    become its own idea of normal."""
    n = counts.assign(day=pd.to_datetime(counts["day"])).groupby("day")["articles"].sum()
    t = pd.DataFrame({"session": sessions, "articles": n.reindex(sessions).fillna(0).to_numpy()})
    t["usual"] = t["articles"].rolling(AROUND, center=True, min_periods=AROUND // 2 + 1).median()
    t["enough"] = (t["articles"] > 0) & (t["articles"] >= LOW * t["usual"]) & (t["articles"] >= LOW * t["articles"].median())
    return t


def coverage(found: pd.DataFrame, weeks: pd.DataFrame, universe: pd.DataFrame, tops=(100, 200)) -> pd.DataFrame:
    """One row per sampled week: the share of the most traded stocks with an attributed article."""
    rows = []
    for w in weeks.itertuples():
        s, f = members(universe, w), found[found["monday"] == w.monday]
        any_, titled = set(f["stock_id"]), set(f.loc[f["how"] == "title", "stock_id"])
        row = {"monday": w.monday, "year": w.last.year}
        for top in tops:
            ids = s.loc[s["sel_rank"] <= top, "stock_id"]
            row[f"top {top}"], row[f"top {top}, in title or link"] = ids.isin(any_).mean(), ids.isin(titled).mean()
        per = f.groupby("stock_id")["url"].nunique().sort_values(ascending=False)
        row["share of ten most covered"] = per.head(10).sum() / per.sum() if len(per) else np.nan
        rows.append(row)
    return pd.DataFrame(rows)


def readable(found: pd.DataFrame) -> pd.Series:
    """Share of attributed articles with a title or a readable link, by year."""
    a = found.drop_duplicates("url")
    return a["readable"].astype(float).groupby(pd.to_datetime(a["monday"]).dt.year).mean()


def draw_check(found: pd.DataFrame, attempt: int = 1, seen=(), n: int = N_CHECK, seed: int = SEED) -> pd.DataFrame:
    """``n`` attributed articles at random, as nearly as possible in equal numbers from each year.

    ``attempt``: 1 for the first check, 2 after a repair, and so on; each has its own draw. ``seen``: links already checked
    in earlier attempts, which are left out, so that a repair is never judged on the articles that prompted it."""
    if attempt in CLOSED and not found["site"].isin(["one.in", "far.example"]).all():      # those two are the artificial websites
        raise RuntimeError(f"Attempt {attempt} is closed: its result is recorded. In the settings, set ATTEMPT = {max(CLOSED) + 1}, "
                           "CHECKED = '', WRONG = None and PRICE_ONLY = [], then run all cells again.")
    known = found["url"].map(lambda u: hashlib.sha256(str(u).encode()).hexdigest()[:16] in SEEN_IN_REPAIR).astype(bool)
    f = found[~known & ~found["url"].isin(set(seen)) & ~found["stock_id"].isin(set(SAME_COMPANY))].sort_values(["monday", "url", "stock_id"])
    year = f["monday"].dt.year
    years, rng = sorted(year.unique()), np.random.default_rng([seed, attempt])
    extra = set(rng.permutation(years)[:n % len(years)])
    parts = [g.iloc[np.sort(rng.choice(len(g), min(len(g), n // len(years) + (y in extra)), replace=False))] for y, g in f.groupby(year)]
    out = pd.concat(parts, ignore_index=True)
    if len(out) < n:                     # a year with too few articles: the rest come from the other years
        key = lambda d: d["url"] + d["stock_id"]
        rest = f[~key(f).isin(set(key(out)))]
        out = pd.concat([out, rest.iloc[np.sort(rng.choice(len(rest), min(len(rest), n - len(out)), replace=False))]], ignore_index=True)
    out.insert(0, "id", np.arange(1, len(out) + 1))
    return out


def check_code(check: pd.DataFrame) -> str:
    return sample_hash(f"{r.id}|{r.url}|{r.stock_id}" for r in check.itertuples())


def verdict(cont: pd.DataFrame, cover: pd.DataFrame, read: pd.Series, wrong: int | None, top: int = 100, year_from: int = 2016) -> pd.DataFrame:
    """The four rules. ``wrong``: errors among the 200 checked articles, None if not yet checked."""
    by = cont.groupby(cont["session"].dt.year)["enough"].mean()
    c = cover[cover["year"] >= year_from].groupby("year")[f"top {top}"].mean()
    r = read[read.index >= year_from]
    r = r.reindex(range(year_from, int(cover["year"].max()) + 1)).fillna(0.0)      # a year without articles fails
    g3 = None if wrong is None else 1 - wrong / N_CHECK
    rows = [("G1", "sessions with a normal supply of news", cont["enough"].mean(), RULES["G1"]),
            ("G1", f"the same in the worst year ({by.idxmin()})", by.min(), RULES["G1_year"]),
            ("G2", f"top {top} with news in a sampled week, worst year ({c.idxmin()})", c.min(), RULES["G2"]),
            ("G3", f"checked articles about the right company, of {N_CHECK}", g3, RULES["G3"]),
            ("G4", f"articles with words to read, worst year ({r.idxmin()})", r.min(), RULES["G4"])]
    out = pd.DataFrame(rows, columns=["rule", "measure", "value", "needed"])
    out["value"] = out["value"].astype(float)
    out["result"] = ["pending" if np.isnan(v) else "PASS" if v >= n - 1e-12 else "FAIL" for v, n in zip(out["value"], out["needed"])]
    return out


def decision(v: pd.DataFrame) -> str:
    """The consequence fixed in advance."""
    failed = set(v.loc[v["result"] == "FAIL", "rule"])
    if failed & {"G1", "G2"}:
        return "REJECTED as the main source. The author decides, by a dated amendment and before any return is examined, what follows."
    if "G3" in failed:
        return "REPAIR THE MATCHING, log the attempt in docs/PLAN.md, and check a new sample."
    if (v["result"] == "pending").any():
        return "PENDING: the hand check decides."
    if "G4" in failed:
        return "ACCEPTED FOR ATTENTION AND TONE ONLY: no language model may be used on it."
    return "ACCEPTED as the main source."
