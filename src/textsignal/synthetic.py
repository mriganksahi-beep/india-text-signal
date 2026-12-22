"""An artificial archive with known filings and planted faults, for the dry run of Lesson 1.

``make_archive`` writes daily zip files in the layouts NSE has used, together with the price-side tables the audit
needs, and returns the truth: every filing written, and every fault. All names and texts are invented.
"""
from __future__ import annotations

import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

LAYOUTS = ["before", "inserted", "clarified", "symbol", "narrow"]
CATS = ["Press Release", "Outcome of Board Meeting", "Updates", "Investor Presentation", "Loss of Share Certificates",
        "Acquisition", "Record Date"]
BODIES = ['{n} has informed the Exchange regarding a press release dated today, titled "New plant opened in district {i}".',
          "{n} has informed the Exchange that the Board of Directors at its meeting has approved item {i}:\n"
          "1. Appointment of an Independent Director (DIN : 000{i})\nNOTE : the notice of item {i} is enclosed.",
          "{n} has informed the Exchange about an order worth Rs. {i} crore &amp; its schedule of delivery to the customer."]


def _record(name: str, symbol: str, category: str, body: str, layout: str) -> str:
    """One record as NSE would print it in the given layout."""
    if layout == "before":
        return f"{name}    {symbol:<10} : {category} {body}"
    if layout in ("inserted", "clarified"):
        sep = " : " if layout == "inserted" else ":"
        k = max(0, 13 - len(symbol) - len(sep))
        if k == 0:
            return f"{name}    {symbol}{sep}{category} {body}"
        return f"{name}    {symbol}{sep}{body[:k]}{category}{body[k - 1:]}"
    gap = "    " if layout == "symbol" else " "
    return f"{name}{gap}{symbol} : {category} {symbol} : {body}"


def make_archive(root: Path | str, start="2015-01-01", end="2017-12-29", n_stocks: int = 60, seed: int = 0,
                 rate: float = 0.35, gap_rate: float = 0.004, unknown_rate: float = 0.01) -> dict:
    """Write the archive under ``root``/pr and return prices, spells and the truth.

    ``rate``: chance that a stock files on a day. ``gap_rate``: chance that a day's file is faulty. ``unknown_rate``:
    share of filings under a symbol that exists nowhere.
    """
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range(start, end)
    ids = [f"STK{chr(65 + i // 26)}{chr(65 + i % 26)}" for i in range(n_stocks)]
    # symbols of different lengths, because the length decides where the category was inserted
    ids = [s + "LONGNAME"[:i % 7] for i, s in enumerate(ids)]
    names = {s: f"{s.title()} Industries Limited" for s in ids}
    half = dates[len(dates) // 2]
    old = {ids[3]: "OLDNAME"}                                       # renamed half-way through
    symbol_on = lambda s, d: old[s] if s in old and d < half else s
    gone, gone_on = ids[-1], dates[int(len(dates) * 0.7)]           # suspended, but keeps on filing
    level = np.sort(rng.uniform(16, 22, n_stocks))[::-1]

    prices = pd.DataFrame({"date": np.repeat(dates, n_stocks), "stock_id": np.tile(ids, len(dates)),
                           "turnover_inr": np.exp(np.tile(level, len(dates)) + 0.2 * rng.standard_normal(n_stocks * len(dates)))})
    prices = prices[~((prices["stock_id"] == gone) & (prices["date"] >= gone_on))].reset_index(drop=True)
    prices["symbol"] = [symbol_on(s, d) for s, d in zip(prices["stock_id"], prices["date"])]
    prices["isin"] = "INE" + prices["stock_id"].str[3:5] + "0"
    fund = pd.DataFrame({"date": dates, "stock_id": "GOLDUNIT", "symbol": "GOLDUNIT", "isin": "INF0000", "turnover_inr": 1.0})
    prices = pd.concat([prices, fund], ignore_index=True)
    spells = pd.DataFrame({"stock_id": ids, "start": pd.Timestamp("2010-01-01"), "end": pd.NaT})

    truth, faults = [], []
    kinds = ["archive missing", "too few stocks", "wrong date", "unreadable", "no announcements file"]
    for t, d in enumerate(dates):
        layout = LAYOUTS[t % len(LAYOUTS)]
        fault = kinds[len(faults) % len(kinds)] if rng.random() < gap_rate else ""
        path = Path(root) / "pr" / str(d.year) / f"PR{d:%d%m%y}.zip"
        path.parent.mkdir(parents=True, exist_ok=True)
        if fault:
            faults.append((d, fault))
        if fault == "archive missing":
            continue
        if fault == "unreadable":
            path.write_bytes(b"PK this is not a zip file")
            continue
        blocks, n = [], 0
        blocks.append("Sample Mutual Fund - Growth Plan    SAMPLEMF01 : Declaration of NAV Sample Asset Management Company "
                      "Limited has informed the Exchange that the Net Asset Value (per unit) is Rs. 10.0")
        if fault != "too few stocks":
            filers = [(names[s], symbol_on(s, d), s, "matched") for s in ids if rng.random() < rate]
            filers += [("Tiny Platform Limited", "TINYSME", None, "sme"), ("Debt Issuer Limited", "DEBTONLY", None, "other"),
                       ("Gold Unit Scheme", "GOLDUNIT", None, "fund")]
            if rng.random() < unknown_rate * len(filers):
                filers.append(("Nowhere Trading Limited", "NOWHERE", None, "unmatched"))
            for name, sym, sid, kind in filers:
                i = int(rng.integers(1000, 9999))
                cat, body = CATS[i % len(CATS)], BODIES[i % len(BODIES)].format(n=name, i=i)
                if layout == "clarified":
                    body = (f'The Exchange has sought clarification from {name} with respect to announcement {i}, regarding '
                            f'"{sym} : {name} has informed the Exchange regarding item {i}".')
                    cat = "Clarification"
                use = "before" if kind == "fund" and layout == "narrow" else layout
                blocks.append(_record(name, sym, cat, body, use))
                n += 1
                if not fault:
                    truth.append({"session": d, "symbol": sym, "stock_id": sid, "kind": kind, "category": cat,
                                  "text": " ".join(body.replace("&amp;", "&").split())})
        stamp = d + pd.Timedelta(hours=16, minutes=20)
        if t % 101 == 50 and not fault:
            stamp = d + pd.Timedelta(days=1, hours=1)               # written after midnight
            faults.append((d, "late"))
        inside = d - pd.Timedelta(days=1) if fault == "wrong date" else d
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            if fault != "no announcements file":
                info = zipfile.ZipInfo(f"An{inside:%d%m%y}.txt", stamp.to_pydatetime().timetuple()[:6])
                z.writestr(info, "COMPANY NAME    SYMBOL    : ANNOUNCEMENTS\r\n" + "\r\n".join(b.replace("\n", "\r\n") for b in blocks) + "\r\n")
            traded = [f"N,EQ,{symbol_on(s, d)},X" for s in ids if not (s == gone and d >= gone_on)]
            z.writestr(f"Pd{d:%d%m%y}.csv", "\n".join(["MKT,SERIES,SYMBOL,SECURITY", "N,EQ,GOLDUNIT,X", "N,N1,DEBTONLY,X"] + traded))
            z.writestr(f"sme{d:%d%m%y}.csv", "MARKET,SERIES,SYMBOL,SECURITY\nN,SM,TINYSME,X")
    return {"pr_dir": Path(root) / "pr", "prices": prices, "spells": spells,
            "truth": pd.DataFrame(truth), "faults": pd.DataFrame(faults, columns=["session", "fault"]), "dates": dates}
