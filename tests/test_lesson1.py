"""Checks on the reader, the matching and the audit. All texts are invented."""
import json
from pathlib import Path

import pandas as pd
import pytest

from nmg.universe import select_universe
from textsignal import audit, link, reader, store, synthetic


@pytest.mark.parametrize("line,symbol,category,start", [
    ("Alpha Steel Limited    ALPHASTEEL : Press Release Alpha Steel Limited has informed the Exchange", "ALPHASTEEL", "Press Release", "Alpha Steel Limited has"),
    ("Betatech Limited    BETA : BetatePress Releaseech Limited has informed the Exchange", "BETA", "Press Release", "Betatech Limited has"),
    (" Gamma Homes Limited    GAMMAHM : GamUpdatesmma Homes Limited has informed the Exchange", "GAMMAHM", "Updates", "Gamma Homes Limited has"),
    ("Delta Bank Limited    DELT:The ExchClarificationhange has sought clarification from Delta", "DELT", "Clarification", "The Exchange has sought"),
    ("Eps Limited    EPS : Outcome of Board Meeting EPS : Eps Limited has informed the Exchange", "EPS", "Outcome of Board Meeting", "Eps Limited has"),
    ("Zeta Mills Limited ZETA : Record Date The record date is 4 May", "ZETA", "Record Date", "The record date"),
    # cases of the kind found by the independent review, with invented names
    ("Theta Mills Limited    THETAMILL:TheClarificatione Exchange has sought clarification from Theta Mills Limited", "THETAMILL", "Clarification", "The Exchange has sought"),
    ("Lambda-Auto Limited    LAMBDAAUTO : News Clarification The Exchange had sought clarification from Lambda-Auto Limited", "LAMBDAAUTO", "News Clarification", "The Exchange had sought"),
    ("XYZ Limited    XYZ : XYZ LimLimited Review Reportmited has informed the Exchange", "XYZ", "Limited Review Report", "XYZ Limited has"),
    ("Omega Tech Limited    OMEGATEC : IOOpen OfferOther Securities Ltd for the acquirer", "OMEGATEC", "Open Offer", "IOther Securities"),
    ("Sigma Homes Limited    SIGMAHM :  SiUpdatesigma Homes Limited has informed the Exchange", "SIGMAHM", "Updates", "Sigma Homes Limited has"),
    ("Kappa Limited    KAPPA : Acquisition Kappa Limited has informed the Exchange", "KAPPA", "Acquisition", "Kappa Limited has"),
])
def test_layouts(line, symbol, category, start):
    df, suspects = reader.parse_announcements("COMPANY NAME    SYMBOL    : ANNOUNCEMENTS\r\n" + line)
    assert len(df) == 1 and not suspects
    r = df.iloc[0]
    assert (r["symbol"], r["category"]) == (symbol, category)
    assert r["text"].startswith(start)


def test_sentences_are_not_headers():
    text = ("Alpha Steel Limited ALPHA : Updates ALPHA : Alpha Steel Limited has informed the Exchange:\n"
            "Appointment of Mr. A B DIN : 00001111\nPlease see NOTE : enclosed\n"
            "Beta Limited BETA : Updates BETA : Beta Limited has informed the Exchange")
    df, _ = reader.parse_announcements(text, {"ALPHA", "BETA"})
    assert list(df["symbol"]) == ["ALPHA", "BETA"]
    assert "NOTE : enclosed" in df.iloc[0]["text"]


def test_missed_header_is_reported():
    text = "Alpha Limited    ALPHA : Updates Alpha Limited has informed\nBeta Limited beta! BETA: text"
    assert reader.parse_announcements("Beta Limited  BETA: text")[1]
    assert len(reader.parse_announcements(text)[0]) == 1


def test_link_uses_the_date():
    d = pd.Timestamp
    spans = pd.DataFrame([("OLD", "NEW", d("2012-01-02"), d("2014-01-01"), False), ("NEW", "NEW", d("2014-01-02"), d("2016-01-01"), False),
                          ("REUSED", "FIRST", d("2011-01-03"), d("2012-01-02"), False), ("REUSED", "SECOND", d("2015-01-02"), d("2016-01-01"), False),
                          ("UNIT", "UNIT", d("2011-01-03"), d("2016-01-01"), True)], columns=["symbol", "stock_id", "first", "last", "fund"])
    seen = pd.DataFrame([("SMALL", "SME"), ("BOND", "N1")], columns=["symbol", "series"])
    cases = [("OLD", "2013-05-01", "NEW", "matched"), ("OLD", "2014-02-01", "NEW", "matched"), ("NEW", "2013-12-27", "NEW", "matched"),
             ("NEW", "2013-01-01", None, "unmatched"), ("REUSED", "2011-06-01", "FIRST", "matched"), ("REUSED", "2015-06-01", "SECOND", "matched"),
             ("REUSED", "2013-06-01", "FIRST", "matched"), ("UNIT", "2013-01-01", None, "fund"), ("SMALL", "2013-01-01", None, "sme"),
             ("BOND", "2013-01-01", None, "other"), ("NOPE", "2013-01-01", None, "unmatched")]
    f = pd.DataFrame([(c[0], d(c[1])) for c in cases], columns=["symbol", "session"])
    got = link.link(f, spans, seen)
    assert [(s if isinstance(s, str) else None, k) for s, k in zip(got["stock_id"], got["kind"])] == [(c[2], c[3]) for c in cases]


def run(tmp_path, **kw):
    s = synthetic.make_archive(tmp_path, **kw)
    out = tmp_path / "tables"
    store.build(s["pr_dir"], out, "2016-01-01", "2017-12-29", workers=2, verbose=False)
    files = store.load(out, "files")
    f = link.link(store.load(out, "filings"), link.symbol_spans(s["prices"]), store.load(out, "series"))
    f["content"], f["words"] = audit.has_content(f["category"], f["text"]), f["text"].str.split().str.len()
    picks, liq = select_universe(s["prices"][["stock_id", "date", "turnover_inr"]], s["spells"], "2017-12-29", 40)
    u = audit.universe_days(picks, liq, "2016-01-01", "2017-12-29")
    sessions = s["dates"][s["dates"] >= "2016-01-01"]
    table = audit.file_table(files, f, u, sessions)
    return s, out, f, u, table, audit.covered(f, u, table)


def test_planted_archive_is_recovered(tmp_path):
    s, out, f, u, table, cover = run(tmp_path)
    truth = s["truth"][s["truth"]["session"] >= "2016-01-01"]
    key = ["session", "symbol", "category", "text", "kind"]
    good = f[f["session"].isin(truth["session"])]
    a = truth[key].sort_values(key).reset_index(drop=True)
    b = good[key].sort_values(key).reset_index(drop=True)
    pd.testing.assert_frame_equal(a, b, check_dtype=False)
    m = good[good["kind"] == "matched"].merge(truth, on=["session", "symbol", "text"], suffixes=("", "_true"))
    assert (m["stock_id"] == m["stock_id_true"]).all() and "OLDNAME" in set(m["symbol"])
    planted = s["faults"][(s["faults"]["fault"] != "late") & (s["faults"]["session"] >= "2016-01-01")]
    bad = table[~table["usable"]]
    assert list(bad["session"]) == list(planted["session"]) and len(bad) > 0
    assert all(r.startswith(p) for r, p in zip(bad["reason"], planted["fault"]))
    late = s["faults"].query("fault == 'late' and session >= '2016-01-01'")["session"]
    assert set(table.loc[table["written_late"], "session"]) == set(late)
    x = table[table["written_late"]].iloc[0]
    assert x["available"] > x["session"]
    # coverage, recomputed the slow way for a few stock-days
    ok = set(table.loc[table["usable"], "session"])
    days = list(table["session"])
    for r in cover.sample(60, random_state=0).itertuples():
        i = days.index(r.session)
        near = [d for d in days[max(0, i - 4):i + 1] if d in ok]
        assert r.recent == bool(((f["stock_id"] == r.stock_id) & f["session"].isin(near)).any())
    v = audit.verdict(table, f, cover, None, top=20)
    assert set(v["result"]) == {"PASS", "pending"} and audit.decision(v).startswith("PENDING")
    assert audit.decision(audit.verdict(table, f, cover, 10, top=20)).startswith("ACCEPTED")
    assert audit.decision(audit.verdict(table, f, cover, 11, top=20)).startswith("REPAIR")
    # the hand check: equal numbers per year, raw text found, the same draw each time
    c = audit.draw_check(f)
    assert len(c) == 200 and c["session"].dt.year.value_counts().tolist() == [100, 100]
    assert c.equals(audit.draw_check(f))
    raw = audit.attach_raw(c.head(5), lambda d: s["pr_dir"] / str(d.year) / f"PR{d:%d%m%y}.zip")
    assert all(r.symbol in r.raw for r in raw.itertuples())


def test_poor_archive_is_rejected(tmp_path):
    _, _, f, _, table, cover = run(tmp_path, gap_rate=0.05, rate=0.10)
    v = audit.verdict(table, f, cover, 0, top=20)
    assert set(v.loc[v["result"] == "FAIL", "rule"]) == {"L1a", "L1c"}
    assert audit.decision(v).startswith("REJECTED")


def test_unknown_symbols_fail_the_match(tmp_path):
    _, _, f, _, table, cover = run(tmp_path, unknown_rate=1.0, rate=0.15)
    v = audit.verdict(table, f, cover, 0, top=20)
    assert v.set_index("rule").loc["L1b", "result"] == "FAIL"


def test_build_resumes(tmp_path):
    s = synthetic.make_archive(tmp_path, start="2016-01-01", end="2016-12-30", n_stocks=20)
    out = tmp_path / "tables"
    store.build(s["pr_dir"], out, "2016-01-01", "2016-12-30", workers=2, verbose=False)
    first = (out / "filings_2016H1.parquet").stat().st_mtime_ns
    (out / "filings_2016H2.parquet").unlink()
    store.build(s["pr_dir"], out, "2016-01-01", "2016-12-30", workers=2, verbose=False)
    assert (out / "filings_2016H1.parquet").stat().st_mtime_ns == first
    assert (out / "filings_2016H2.parquet").exists()


def test_ordinary_lines_do_not_start_a_filing():
    text = ("Infotech Limited INFOTEC : Updates INFOTEC : Infotech Limited has informed the Exchange\n"
            "Mr. A Kumar     DIN : 00012345\nThe scrip code on BSE : 500000\nof the Company CIN : L00000\n"
            "Meeting details INFOTEC : enclosed    BSE : Mumbai")
    df, _ = reader.parse_announcements(text, {"INFOTEC", "BSE"})
    assert list(df["symbol"]) == ["INFOTEC"] and "00012345" in df.iloc[0]["text"]


def test_missed_header_without_limited_is_reported():
    text = ("Alpha Limited ALPHA : Updates ALPHA : Alpha Limited has informed the Exchange\n"
            "Institute of Something XYZQ : Updates it has informed")
    df, suspects = reader.parse_announcements(text, {"ALPHA"})
    assert len(df) == 1 and len(suspects) == 1


def test_drive_failure_is_never_a_gap(tmp_path, monkeypatch):
    s = synthetic.make_archive(tmp_path, start="2016-01-01", end="2016-02-29", n_stocks=8, gap_rate=0)
    out, real = tmp_path / "tables", Path.read_bytes
    count = {"n": 0}

    def flaky(self):                     # every third read fails once
        count["n"] += 1
        if self.suffix == ".zip" and count["n"] % 3 == 0:
            raise OSError(5, "Input/output error")
        return real(self)
    monkeypatch.setattr(reader.time, "sleep", lambda s: None)
    monkeypatch.setattr(Path, "read_bytes", flaky)
    store.build(s["pr_dir"], out, "2016-01-01", "2016-02-29", workers=1, verbose=False)
    assert (store.load(out, "files")["status"] == "ok").all()

    def dead(self):
        raise OSError(5, "Input/output error")
    monkeypatch.setattr(Path, "read_bytes", dead)
    with pytest.raises(OSError):
        store.build(s["pr_dir"], tmp_path / "other", "2016-01-01", "2016-02-29", workers=1, verbose=False)
    assert not (tmp_path / "other" / "manifest.csv").exists()


def test_damaged_archives_do_not_stop_the_build(tmp_path):
    s = synthetic.make_archive(tmp_path, start="2016-01-01", end="2016-01-15", n_stocks=8, gap_rate=0)
    path = sorted(s["pr_dir"].glob("*/*.zip"))[2]
    good = path.read_bytes()
    bad = 0
    for at in range(45, len(good), 7):   # damage one stretch of bytes at a time
        path.write_bytes(good[:at] + b"\xff\x00\xff\x13" + good[at + 4:])
        bad += reader.read_archive(path)["status"].startswith("unreadable")
    assert bad > 20


def test_copies_made_by_drive_are_ignored(tmp_path):
    s = synthetic.make_archive(tmp_path, start="2016-01-01", end="2016-01-15", n_stocks=8, gap_rate=0)
    path = sorted(s["pr_dir"].glob("*/*.zip"))[0]
    (path.parent / f"{path.stem} (1).zip").write_bytes(path.read_bytes())
    assert sum(len(v) for v in store.list_archives(s["pr_dir"], "2016-01-01", "2016-01-15").values()) == len(s["dates"])


def test_late_and_repeated_files():
    days = pd.bdate_range("2016-01-04", periods=5)
    files = pd.DataFrame({"session": days, "status": "ok", "written_at": days + pd.Timedelta(hours=16), "n_records": 1,
                          "n_fund": 0, "n_suspects": 0, "suspects": "", "digest": ["a", "b", "b", "c", "d"]})
    files.loc[0, "written_at"] = days[1] + pd.Timedelta(hours=1)      # after midnight: the next session's evening
    files.loc[1, "written_at"] = days[2] + pd.Timedelta(hours=18)     # after the next close: the session after that
    files.loc[3, "written_at"] = pd.NaT
    f = pd.DataFrame({"session": days[:0], "stock_id": [], "kind": []})
    u = pd.DataFrame({"session": days, "stock_id": "A", "sel_rank": 1})
    t = audit.file_table(files, f, u, days)
    assert list(t["available"]) == [days[1], days[3], days[2], days[3], days[4]]
    assert t.loc[2, "status"] == "repeats an earlier file" and list(t["time_unknown"]) == [False, False, False, True, False]


def test_committed_notebooks_hold_no_output():
    for p in (Path(__file__).parents[1] / "notebooks").glob("*.ipynb"):
        nb = json.loads(p.read_text())
        assert nb["metadata"]["colab"]["private_outputs"]
        assert all(not c.get("outputs") for c in nb["cells"]), f"{p.name} contains outputs: announcement text must not be committed"
