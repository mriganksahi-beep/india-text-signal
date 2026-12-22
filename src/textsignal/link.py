"""Tie each filing to a stock of the price data, using only the symbol and the date.

The data layer gives every company one permanent ``stock_id`` across changes of symbol. ``symbol_spans`` records
between which dates each symbol traded as which stock; ``link`` reads a filing's symbol as of its date.
"""
from __future__ import annotations

import pandas as pd

EARLY = pd.Timedelta(days=10)            # a new symbol may appear in a filing shortly before its first trade
KINDS = ["matched", "fund", "sme", "other", "unmatched"]


def symbol_spans(panel: pd.DataFrame) -> pd.DataFrame:
    """symbol, stock_id, first, last, fund. ``panel``: date, symbol, stock_id, isin of every traded row."""
    g = panel.groupby(["symbol", "stock_id"], observed=True, sort=False)
    out = g["date"].agg(first="min", last="max").reset_index()
    fund = panel.loc[panel["isin"].astype("string").str.startswith("INF").fillna(False), ["symbol", "stock_id"]].drop_duplicates()
    out = out.merge(fund.assign(fund=True), on=["symbol", "stock_id"], how="left")
    out["fund"] = out["fund"].eq(True)
    return out.astype({"symbol": str, "stock_id": str})


def load_symbol_spans(prices_path) -> pd.DataFrame:
    """The spans of the real price data. Reads identifiers and dates only: no price and no return is loaded."""
    import pyarrow.parquet as pq
    t = pq.read_table(prices_path, columns=["date", "symbol", "stock_id", "isin"],
                      read_dictionary=["symbol", "stock_id", "isin"])
    return symbol_spans(t.to_pandas())


def link(filings: pd.DataFrame, spans: pd.DataFrame, series_seen: pd.DataFrame) -> pd.DataFrame:
    """Add ``stock_id`` and ``kind`` to the filings.

    ``series_seen``: symbol, series for every symbol in the daily archives; 'SME' marks the small-company platform.

    matched    the symbol has traded as a stock by this date (or starts within ten days). A company that has been
               suspended or has left the exchange stays matched, and so does an old symbol used after a rename.
    fund       a unit of a fund (its ISIN begins INF).
    sme        the symbol is known only from the small-company platform at this date.
    other      the symbol is known only from debt or another non-equity series.
    unmatched  none of these. It includes a symbol whose shares first trade much later, because reading it as that
               stock would use the future. These count against the source.
    """
    by_symbol = {s: list(g.sort_values("first")[["first", "last", "stock_id", "fund"]].itertuples(index=False, name=None))
                 for s, g in spans.groupby("symbol")}
    sme = set(series_seen.loc[series_seen["series"].isin(["SME", "SM", "ST"]), "symbol"])
    other = set(series_seen.loc[~series_seen["series"].isin(["SME", "SM", "ST", "EQ", "BE", "BZ"]), "symbol"])

    def one(symbol, session):
        held = [s for s in by_symbol.get(symbol, []) if s[0] <= session + EARLY]
        if held:
            inside = [s for s in held if s[0] <= session <= s[1]]
            _, _, stock_id, fund = (inside or held)[-1]
            return (None, "fund") if fund else (stock_id, "matched")
        if symbol in sme:
            return None, "sme"
        if symbol in other:
            return None, "other"
        return None, "unmatched"

    pairs = filings[["symbol", "session"]].drop_duplicates()
    found = {(s, d): one(s, d) for s, d in pairs.itertuples(index=False)}
    res = [found[k] for k in zip(filings["symbol"], filings["session"])]
    return filings.assign(stock_id=[r[0] for r in res], kind=[r[1] for r in res])
