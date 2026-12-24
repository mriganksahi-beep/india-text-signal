"""Checks on the name matching and on the audit of GDELT."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from nmg.universe import select_universe
from textsignal import audit, gdelt, names, newsaudit, synthetic_news

LIST = names.load_names(Path(__file__).parents[1] / "reference/company_names.csv")
ALL = set(LIST["stock_id"].dropna()) - {""}


def match(title="", url="", orgs="", listed=True, day="2018-06-01", universe=ALL):
    return names.Matcher(LIST, day, universe).article(title, url, orgs, listed)


@pytest.mark.parametrize("title,expected", [
    ("HDFC Bank Q3 results: profit up 20%", {"HDFCBANK"}),
    ("HDFC Mutual Fund launches new scheme", set()),
    ("L&amp;T wins order worth Rs 2,000 crore", {"LT"}),
    ("L&T Finance raises funds", {"LTF"}),
    ("Dr Reddy’s Labs gets USFDA nod", {"DRREDDY"}),
    ("Titan shares jump 5% on strong demand", {"TITAN"}),
    ("Scientists study clouds on Titan, Saturn's moon", set()),
    ("Arvind Kejriwal meets the lieutenant governor", set()),
    ("Reserve Bank of India holds rates", set()),
    ("State Bank of India cuts lending rates", {"SBIN"}),
    ("Buy Maruti Suzuki; target of Rs 9,000: Motilal Oswal", {"MARUTI"}),
    ("Motilal Oswal Financial Services Q2 profit rises", {"MOTILALOFS"}),
    ("India needs self-reliance in defence, says minister", set()),
    ("Tata Motors and Maruti Suzuki report higher sales", {"TMPV", "MARUTI"}),
    ("Tata Group to invest in airports", set()),
    # cases of the kind found by the independent review
    ("HDFC Bank's Q3 net profit rises 20%", {"HDFCBANK"}),
    ("Airtel's new plan takes on rivals", {"BHARTIARTL"}),
    ("HDFC, Bank of Baroda cut home loan rates", {"HDFC", "BANKBARODA"}),
    ("Russian oil: India imports more", set()),
    ("BSE Odisha results 2018 declared", set()),
    ("BSE Q1 profit up on higher volumes", {"BSE"}),
    ("TCS on foreign remittances explained", set()),
    ("Heavy rain expected in Mumbai - NDTV", set()),
    ("WHO says global health emergency is over", set()),
    ("Gujarat Titans win the final", set()),
])
def test_headlines(title, expected):
    assert set(match(title)) == expected


def test_links_are_read_when_there_is_no_title():
    assert set(match(url="https://www.livemint.com/Companies/AbC123xyz/Larsen-Toubro-bags-orders-worth-1500-crore.html")) == {"LT"}
    assert set(match(url="https://economictimes.indiatimes.com/markets/stocks/news/lupin-gets-usfda-approval-for-generic-drug/articleshow/51326789.cms")) == {"LUPIN"}
    assert names.link_words("https://www.moneycontrol.com/news/5123456.html") == ""


def test_links_drop_the_sign_and_the_apostrophe():
    link = lambda w: set(match(url=f"https://www.livemint.com/Companies/{w}.html"))
    assert link("HDFC-Banks-net-profit-rises-20") == {"HDFCBANK"}
    assert link("lt-bags-orders-worth-1500-crore") == link("l-t-wins-large-order") == {"LT"}
    assert link("mm-q3-profit-rises") == {"M&M"}


def test_a_long_outage_is_seen():
    s = pd.bdate_range("2015-03-02", "2026-11-30")
    for gone in (15, 21, 60, 203):
        n = np.full(len(s), 4000)
        n[1500:1500 + gone] = 40
        c = newsaudit.continuity(pd.DataFrame({"day": s, "site": "x", "articles": n}), s)
        assert (~c["enough"]).sum() == gone


def test_a_lieutenant_is_not_larsen_and_toubro():
    link = lambda w: set(match(url=f"https://www.example.in/news/{w}/"))
    assert not link("lt-guv-reviews-the-vaccination-drive") and not link("lt-gen-sharma-takes-command")
    assert not link("lt-guvs-order-challenged") and not link("l-t-governors-powers-defined") and not link("maruti-raos-daughter-returns")
    assert link("lt-general-counsel-resigns") == link("lt-wins-a-large-order") == link("l-t-wins-an-order") == {"LT"}
    assert not match("Veteran actor Maruti Rao remembered by friends") and match("Maruti sales rise in March")


def test_passing_mentions_are_left_out():
    s = synthetic_news.make()
    w = next(newsaudit.choose_weeks(s["dates"][s["dates"] >= "2015-03-01"]).itertuples())
    stocks = pd.DataFrame({"stock_id": list(s["full"]), "sel_rank": range(1, 41)})
    a = synthetic_news.week(s, w)[0]
    both, kept = newsaudit.attribute(a, s["names"], w, stocks, mentions=True), newsaudit.attribute(a, s["names"], w, stocks)
    assert set(both["how"]) == {"title", "mention"} and set(kept["how"]) == {"title"}
    assert len(kept) == (both["how"] == "title").sum()


def test_names_follow_the_date_the_website_and_the_universe():
    assert set(match("Tata Motors sales rise", day="2026-05-01")) == {"TMCV"}
    assert set(match("KPIT Technologies wins a contract", day="2018-01-05")) == {"BSOFT"}
    assert not match("ITC to open ten hotels", listed=False) and match("ITC to open ten hotels")
    assert not match("Infosys wins a contract", universe={"TCS"})
    assert set(match("Tata Motors sales rise", universe={"TMPV", "TATAMTRDVR"})) == {"TMPV", "TATAMTRDVR"}


def test_organisations_and_round_ups():
    assert match("Firms to hire more staff", orgs="Infosys Ltd;World Bank") == {"INFY": "mention"}
    assert match("Stocks in the news today", orgs="Infosys;Wipro;Tata Steel;Lupin;Cipla;Maruti Suzuki") == {}
    assert match("Infosys and others in the news", orgs="Infosys;Wipro;Tata Steel;Lupin;Cipla;Maruti Suzuki") == {"INFY": "title"}


def test_every_name_belongs_to_one_stock_at_a_time():
    x = LIST[LIST["rule"] != "not"]
    for day in pd.date_range("2015-03-02", "2026-11-30", freq="QS"):
        live = x[(x["from"].isna() | (pd.to_datetime(x["from"]) <= day)) & (x["until"].isna() | (pd.to_datetime(x["until"]) >= day))]
        assert not live["match"].duplicated().any(), live[live["match"].duplicated(keep=False)]


def test_a_week_is_friday_evening_to_friday_evening():
    sql = gdelt.week_sql("2024-03-04")
    assert "TIMESTAMP('2024-03-01')" in sql and "TIMESTAMP('2024-03-08')" in sql
    assert "BETWEEN DATE '2024-03-02' AND DATE '2024-03-08'" in sql and "INTERVAL 570 MINUTE" in sql
    shift = lambda utc: (pd.Timestamp(utc) + pd.Timedelta(minutes=570)).date().isoformat()
    assert shift("2024-03-04 14:29") == "2024-03-04" and shift("2024-03-04 14:30") == "2024-03-05"      # 8 pm in India


def run(**kw):
    s = synthetic_news.make(**kw)
    picks, liq = select_universe(s["prices"], s["spells"], "2017-12-29", 30)
    u = audit.universe_days(picks, liq, "2015-03-01", "2017-12-29")
    sessions = s["dates"][s["dates"] >= "2015-03-01"]
    weeks = newsaudit.choose_weeks(sessions)
    found, truth = [], set()
    for w in weeks.itertuples():
        a, t = synthetic_news.week(s, w)
        m = newsaudit.members(u, w)
        found.append(newsaudit.attribute(a, s["names"], w, m, mentions=True))
        truth |= {(url, i) for url, i in t if i in set(m["stock_id"])}
    found = pd.concat(found, ignore_index=True)
    cont = newsaudit.continuity(synthetic_news.counts(s, sessions), sessions)
    return s, weeks, found, truth, cont, newsaudit.coverage(found, weeks, u, (15, 30)), u


def test_planted_news_is_recovered():
    s, weeks, found, truth, cont, cover, u = run()
    assert len(weeks) == 12 and weeks["quarter"].is_unique and weeks.equals(newsaudit.choose_weeks(s["dates"][s["dates"] >= "2015-03-01"]))
    assert set(zip(found["url"], found["stock_id"])) == truth and not found.duplicated(["url", "stock_id"]).any()
    w = weeks.iloc[3]
    ids = set(u.loc[(u["session"] == w["last"]) & (u["sel_rank"] <= 15), "stock_id"])
    got = {i for url, i in truth if url in set(found.loc[found["monday"] == w["monday"], "url"])} & ids
    assert np.isclose(cover.iloc[3]["top 15"], len(got) / len(ids))
    v = newsaudit.verdict(cont, cover, newsaudit.readable(found), None, top=15)
    assert set(v["result"]) == {"PASS", "pending"} and newsaudit.decision(v).startswith("PENDING")
    check = newsaudit.draw_check(found)
    assert len(check) == 200 and check["monday"].dt.year.value_counts().max() - check["monday"].dt.year.value_counts().min() <= 1
    assert newsaudit.check_code(check) == newsaudit.check_code(newsaudit.draw_check(found))
    for wrong, word in ((20, "ACCEPTED as"), (21, "REPAIR")):
        assert newsaudit.decision(newsaudit.verdict(cont, cover, newsaudit.readable(found), wrong, top=15)).startswith(word)


def test_thin_news_and_outages_are_rejected():
    _, _, found, _, cont, cover, _ = run(p_news=0.1)
    v = newsaudit.verdict(cont, cover, newsaudit.readable(found), 0, top=15)
    assert set(v.loc[v["result"] == "FAIL", "rule"]) == {"G2"} and newsaudit.decision(v).startswith("REJECTED")
    _, _, found, _, cont, cover, _ = run(outage=16)
    v = newsaudit.verdict(cont, cover, newsaudit.readable(found), 0, top=15)
    assert set(v.loc[v["result"] == "FAIL", "rule"]) == {"G1"}


def test_unreadable_articles_limit_the_use():
    _, _, found, _, cont, cover, _ = run()
    v = newsaudit.verdict(cont, cover, newsaudit.readable(found.assign(readable=found["monday"].dt.year != 2016)), 0, top=15)
    assert newsaudit.decision(v).startswith("ACCEPTED FOR ATTENTION")


def test_nothing_is_paid_for_twice_or_saved_empty(tmp_path):
    calls = []
    get = lambda: calls.append(1) or pd.DataFrame({"a": [1]})
    newsaudit.fetch(tmp_path / "x.parquet", get, "q")
    newsaudit.fetch(tmp_path / "x.parquet", get, "q")
    assert len(calls) == 1
    with pytest.raises(RuntimeError, match="different query"):
        newsaudit.fetch(tmp_path / "x.parquet", get, "another q")
    with pytest.raises(RuntimeError, match="nothing was saved"):
        newsaudit.fetch(tmp_path / "y.parquet", lambda: pd.DataFrame({"a": []}))
    assert not (tmp_path / "y.parquet").exists() and len(calls) == 1


def test_a_second_attempt_draws_new_articles():
    _, _, found, *_ = run()
    one = newsaudit.draw_check(found)
    two = newsaudit.draw_check(found, 2, one["url"])
    assert len(two) == 200 and not set(one["url"]) & set(two["url"])


def test_a_closed_attempt_cannot_be_drawn_again():
    _, _, found, *_ = run()
    with pytest.raises(RuntimeError, match="ATTEMPT = 3"):
        newsaudit.draw_check(found.assign(site="livemint.com"), 1)
    with pytest.raises(RuntimeError, match="Attempt 2 is closed"):
        newsaudit.draw_check(found.assign(site="livemint.com"), 2)
    assert len(newsaudit.draw_check(found.assign(site="livemint.com"), 3)) == 200


# faults of the kinds met in the second attempt, in invented words
@pytest.mark.parametrize("title,url,day,expected", [
    ("Broker's call: L&T Fin (Buy)", "", "2024-01-04", {"LTF"}),
    ("", "https://www.moneycontrol.com/news/experts-pick-a-stock-idea-for-today-123.html", "2019-02-04", set()),
    ("Idea shares fall after results", "", "2017-02-13", {"IDEA"}),
    ("RRB NTPC practice paper with answers", "", "2024-09-25", set()),
    ("NTPC commissions a solar plant", "", "2024-09-25", {"NTPC"}),
    ("SBI PO recruitment notification is out", "", "2024-09-25", set()),
    ("NTPC admit card released, download here", "", "2024-09-25", set()),
    ("Six scholars receive the Infosys Prize", "", "2024-09-25", set()),
    ("Exide Life Insurance names a new chief", "", "2018-09-25", set()),
    ("Global Pumps Market Report 2021: Key Players Cipla, Lupin", "", "2021-09-25", set()),
    ("Punjab National Bank vs A Kumar on 1 March, 2022", "https://indiankanoon.org/doc/1/", "2022-03-02", set()),
    ("Buy Lupin tomorrow for a big target", "https://mmb.moneycontrol.com/forum-topics/stocks/lupin-1.html", "2021-03-02", set()),
    ("Accenture results lift the mood", "https://www.livemint.com/market/accenture-results-tcs-infosys-wipro-117.html", "2024-09-27", set()),
    ("fullstory", "https://www.outlookindia.com/newsscroll/lupin-shares-jump-after-results/119", "2020-11-10", {"LUPIN"}),
    ("Rural demand is stable, says Motilal Oswal", "", "2025-11-04", set()),
    ("Motilal Oswal midcap fund doubles money", "", "2025-11-04", set()),
    ("Motilal Oswal expects Nifty to hit a new high", "", "2025-11-04", set()),
    ("SEBI fines Motilal Oswal", "", "2025-11-04", {"MOTILALOFS"}),
    ("RBI bars IIFL Finance from gold loans", "", "2024-03-05", {"IIFL"}),
    ("Dixon Technologies shares surge on 25% earnings CAGR guidance", "", "2024-09-25", {"DIXON"}),
    ("Maruti Suzuki expects car market growth to slow in 2024", "", "2024-01-05", {"MARUTI"}),
    ("Infosys cuts guidance as market outlook worsens", "", "2024-01-05", {"INFY"}),
    ("Adani Ports signs prelim pact for port", "", "2024-01-05", {"ADANIPORTS"}),
    ("Infosys recruitment 2024: company to hire 20,000 freshers", "", "2024-01-05", {"INFY"}),
    ("NBCC Recruitment 2020: 100 vacancies notified", "", "2020-11-10", set()),
    ("Lupin Q2", "https://www.example.in/a/b", "2020-11-10", {"LUPIN"}),
    ("Reliance Industries profit rises", "https://www.example.in/forum-for-growth/reliance-1", "2020-11-10", {"RELIANCE"}),
    ("HDFC Q4 results today: what to expect", "", "2023-04-14", set()),
    ("HDFC cuts home loan rates", "", "2023-04-14", {"HDFC"}),
    ("HDFC Ltd profit rises", "", "2023-04-14", {"HDFC"}),
    ("HDFC cuts home loan rates", "", "2024-04-14", {"HDFCBANK"}),
])
def test_faults_of_the_second_attempt(title, url, day, expected):
    assert set(match(title, url, day=day)) == expected


def test_the_foreign_parent_is_not_the_indian_company():
    assert not match("Colgate-Palmolive raises its dividend", listed=False) and match("Colgate-Palmolive India raises prices", listed=False)


def test_a_week_without_news_does_not_stop_the_run():
    s = synthetic_news.make()
    w = next(newsaudit.choose_weeks(s["dates"][s["dates"] >= "2015-03-01"]).itertuples())
    empty = newsaudit.attribute(synthetic_news.week(s, w)[0].iloc[:0], s["names"], w, pd.DataFrame({"stock_id": ["A"], "sel_rank": [1]}))
    assert len(empty) == 0 and len(newsaudit.readable(empty)) == 0


def test_a_week_in_which_the_source_was_down_counts_as_no_news(tmp_path):
    days = pd.date_range("2025-05-01", "2025-08-01")
    n = [0 if pd.Timestamp("2025-06-15") <= d <= pd.Timestamp("2025-07-01") else 4000 for d in days]
    pd.DataFrame({"day": days.date, "site": "one.in", "articles": n}).to_parquet(tmp_path / "counts.parquet")
    nothing = lambda: pd.DataFrame([], columns=newsaudit.WEEK_COLUMNS)
    down = newsaudit.fetch(tmp_path / "week_20250623.parquet", nothing, "q")
    assert len(down) == 0 and len(newsaudit.fetch(tmp_path / "week_20250623.parquet", None, "q")) == 0
    for other in ("week_20250714", "week_20250616", "week_20250804"):     # normal, only partly down, and beyond the counts
        with pytest.raises(RuntimeError, match="nothing was saved"):
            newsaudit.fetch(tmp_path / f"{other}.parquet", nothing, "q")
    s = synthetic_news.make()
    weeks = newsaudit.choose_weeks(s["dates"][s["dates"] >= "2015-03-01"]).head(2)
    u = pd.DataFrame({"session": weeks["last"], "stock_id": "A", "sel_rank": 1})
    found = pd.DataFrame({"monday": [weeks["monday"][0]], "url": ["x"], "stock_id": ["A"], "how": ["title"]})
    assert list(newsaudit.coverage(found, weeks, u, (1,))["top 1"]) == [1.0, 0.0]

