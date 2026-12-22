"""An artificial news record with known articles and planted traps, for the dry run of Lesson 1b. All names are invented."""
from __future__ import annotations

import numpy as np
import pandas as pd

from textsignal.names import normalise

FIRST = "Avoka Belmar Cindral Dorvane Elkora Fenwark Galdora Hestrin Ixora Jorvel Kelmont Landrix Morvane Nestrel Orlina Pelwood Quistar Rundell Sarvona Tolmark".split()
LAST = ["Steel", "Pharma"]


def make(start="2014-06-02", end="2017-12-29", p_news: float = 0.5, titles_from="2017-01-01", outage: int = 0, seed: int = 0) -> dict:
    """``p_news``: a middling stock's chance of news on a day. ``outage``: sessions in 2017 with no news at all."""
    rng = np.random.default_rng(seed)
    ids = [f"{f.upper()[:6]}{l[0]}" for f in FIRST for l in LAST]
    full = {i: f"{f} {l}" for i, (f, l) in zip(ids, [(f, l) for f in FIRST for l in LAST])}
    dates = pd.bdate_range(start, end)
    level = np.sort(rng.uniform(16, 22, len(ids)))[::-1]
    prices = pd.DataFrame({"date": np.repeat(dates, len(ids)), "stock_id": np.tile(ids, len(dates)),
                           "turnover_inr": np.exp(np.tile(level, len(dates)) + 0.1 * rng.standard_normal(len(ids) * len(dates)))})
    spells = pd.DataFrame({"stock_id": ids, "start": pd.Timestamp("2010-01-01"), "end": pd.NaT})
    # one stock's name is also an ordinary word, one is a broker, and one shares its name with a fund
    word, fund = ids[0], ids[1]
    rows = [(i, n, "anywhere") for i, n in full.items() if i != word] + [(word, "Harvest", "weak"), ("", f"{full[fund]} Mutual Fund", "not")]
    names = pd.DataFrame([{"stock_id": i, "name": n, "match": normalise(n), "rule": r, "source": "planted", "from": None, "until": None} for i, n, r in rows])
    return {"prices": prices, "spells": spells, "names": names, "full": full, "word": word, "fund": fund, "dates": dates, "p": p_news,
            "titles_from": pd.Timestamp(titles_from), "rng_seed": seed, "outage": outage}


def counts(s: dict, sessions) -> pd.DataFrame:
    """Daily articles by website, with ``outage`` empty sessions in 2017."""
    rng = np.random.default_rng(s["rng_seed"] + 1)
    days = pd.date_range(sessions[0] - pd.Timedelta(days=3), sessions[-1])
    gone = set(sessions[sessions.year == 2017][60:60 + s["outage"]])
    return pd.DataFrame([(d.date(), site, int(rng.integers(150, 250))) for d in days if d not in gone for site in ("one.in", "two.in")],
                        columns=["day", "site", "articles"])


def week(s: dict, w) -> tuple[pd.DataFrame, set]:
    """The articles of one week and the truth: a set of (url, stock_id) pairs that should be found."""
    rng = np.random.default_rng([s["rng_seed"], w.monday.toordinal()])
    rows, truth, n = [], set(), 0

    def add(words, orgs="", listed=True, who=()):
        nonlocal n
        n += 1
        day = (w.monday + pd.Timedelta(days=int(rng.integers(-2, 5)))).date()
        url = f"https://one.in/companies/{normalise(words).replace(' ', '-')}-{w.monday:%y%m%d}{100 + n}.html"
        title = words.replace("&", "&amp;") if w.monday >= s["titles_from"] else None
        rows.append((day, "one.in" if listed else "far.example", url, title, orgs, float(rng.normal()), listed))
        truth.update((url, i) for i in who)

    for k, i in enumerate(s["full"]):
        for _ in range(rng.binomial(5, s["p"])):
            if i == s["word"]:
                add("Harvest shares rise after strong demand", who=[i])
            else:
                add(f"{s['full'][i]} wins a large order from the railways", who=[i])
    some = [i for i in s["full"] if i != s["word"]]
    add("Farmers expect a good harvest this winter")                                     # an ordinary word
    add("Harvest shares rise abroad today", listed=False)                                # the same word on a foreign website
    add(f"{s['full'][s['fund']]} Mutual Fund launches a new scheme for savers")          # a fund, not the company
    add("Ministers meet to discuss the road programme", orgs=";".join(s["full"][i] for i in some[5:15]))       # a round-up
    add("Ministers meet to discuss the port programme", orgs=f"World Bank;{s['full'][some[7]]} Ltd", who=[some[7]])   # named among organisations
    rows.append(rows[0])                                                                 # the same article seen twice
    df = pd.DataFrame(rows, columns=["day", "site", "url", "title", "organisations", "tone", "listed"])
    return df, truth
