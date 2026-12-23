"""Find which companies an article names, from its title, its link and the organisations GDELT lists.

The names and their rules are in reference/company_names.csv (see scripts/build_names.py). At each point of a text the
longest name wins, so 'HDFC Bank' is never also counted as 'HDFC'.
"""
from __future__ import annotations

import html
import re
from urllib.parse import unquote, urlsplit

import pandas as pd

# words that show an ordinary word is being used as a company's name
CUES = set("ltd limited share shares stock stocks q1 q2 q3 q4 results result profit profits earnings revenue dividend board ipo "
           "quarterly quarter pat ebitda buyback mcap".split())
BROKER_CUES = set("buy sell hold target accumulate reduce neutral add overweight underweight outperform tp rating upgrade "
                  "downgrade initiates maintains recommends".split())
BROKERS = {"ISEC", "MOTILALOFS", "EDELWEISS", "IIFL", "JMFINANCIL", "ANGELONE", "GEOJITFSL", "RELIGARE", "NUVAMA"}
SAME_COMPANY = {"TATAMTRDVR": "TMPV"}    # a second class of shares in the same company: it shares that company's news
STRONG_CUES = CUES - {"results", "result", "stock", "stocks", "board"}      # for names that also occur in exam and football news
EXAMS = {"BSE", "ITI", "EPL"}
EXCHANGES_AND_PRESS = {"BSE", "NDTV", "TV18BRDCST", "NETWORK18", "HTMEDIA", "HMVL", "DBCORP", "JAGRAN", "TVTODAY"}      # GDELT lists these as sources
PRESS = re.compile(r"(?i)\s[-–—|]\s[^-–—|]*\b(ndtv|tv18|network18|news18|times|mint|livemint|moneycontrol|standard|express|hindu|business ?line|firstpost|"
                   r"business today|zee ?biz|zee business|bloomberg|bq ?prime|news|india today|herald|iifl|outlook|forbes)\b[^-–—|]*$")
RANKS = r"(guv|gov|governor|gen|genl|general|col|colonel|cdr|cmdr|commander|governorship)s?\b(?! (insurance|counsel))"
NO_PLURAL = {"indian bank", "union bank", "federal bank", "corporation bank", "indigo", "jio", "central bank of india"}
MATCHER_VERSION = 3                      # part of the approval code, so that a change of method asks for approval again
MAX_LISTED = 5                           # an article whose organisations include more of our stocks than this is a round-up


def normalise(text: str, breaks: bool = False) -> str:
    """Lower case, '&' as 'and', possessives removed, single spaces for all other punctuation.

    With ``breaks``, a comma, colon, dash or similar mark becomes '|', which no name can cross: in 'HDFC, Bank of
    Baroda' there is no 'HDFC Bank'."""
    text = html.unescape(str(text)).lower().replace("&", " and ")
    text = re.sub(r"[’'`]s\b", "", text)
    text = re.sub(r"[’'`]", "", text)
    if breaks:
        text = re.sub(r",(?!\d)|[;:|?!…]|\s[-–—]\s", " | ", text)
        return " ".join(re.sub(r"[^a-z0-9|]+", " ", text).split())
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text).split())


def title_words(title: str) -> str:
    """A title without the name of the website at its end, ready to be searched."""
    title = html.unescape(title or "")
    return normalise(PRESS.sub("", title), breaks=True)


def link_words(url: str) -> str:
    """The readable words of an article's address: the longest hyphenated or underscored part of its path."""
    try:
        parts = unquote(urlsplit(url).path).split("/")
    except ValueError:
        return ""
    best = max(parts, key=lambda p: len(re.findall(r"[A-Za-z]{2,}", p)) if re.search(r"[-_+ ]", p) else 0, default="")
    if not re.search(r"[-_+ ]", best):
        return ""
    words = normalise(re.sub(r"\.\w{2,5}$", "", best))
    # links drop the '&' of L&T and M&M; but 'lt guv' is a lieutenant governor
    words = re.sub(rf"(\bl t|^lt)\b(?! {RANKS})", "l and t", words)
    return re.sub(r"\bm m\b|^mm\b", "m and m", words)


def readable_words(title: str, url: str) -> int:
    """How many real words a reader has: words of letters in the title, or else in the link."""
    return sum(bool(re.search(r"[a-z]{2}", w)) for w in (title_words(title) or link_words(url)).split())


class Matcher:
    """Names valid in a given week for a given universe."""

    def __init__(self, names: pd.DataFrame, day, universe: set[str]):
        day = pd.Timestamp(day)
        live = names[(names["from"].isna() | (pd.to_datetime(names["from"]) <= day)) & (names["until"].isna() | (pd.to_datetime(names["until"]) >= day))]
        self.universe, self.first = set(universe), {}
        self.twins = {k: v for k, v in SAME_COMPANY.items() if k in self.universe and v in self.universe}
        for r in live.itertuples():
            words = tuple(r.match.split())
            forms = {words}
            if "and" in words:           # links often drop the '&': 'larsen-toubro'
                bare = tuple(w for w in words if w != "and")
                if len("".join(bare)) >= 4 or len(bare) > 2:
                    forms.add(bare)
            if r.rule in ("anywhere", "local") and r.match not in NO_PLURAL and not words[-1].endswith("s"):
                forms |= {f[:-1] + (f[-1] + "s",) for f in forms}      # links and GDELT turn "Bank's" into 'banks'
            for w in forms:
                self.first.setdefault(w[0], []).append((w, r.stock_id if isinstance(r.stock_id, str) else "", r.rule))
        for v in self.first.values():
            v.sort(key=lambda x: -len(x[0]))

    def scan(self, text: str) -> list[tuple[str, str, bool, int]]:
        """(stock_id, rule, beside a business word, position) for every name in a normalised text, longest names first."""
        words, i, out = text.split(), 0, []
        while i < len(words):
            for name, sid, rule in self.first.get(words[i], ()):
                n = len(name)
                if tuple(words[i:i + n]) == name:
                    near = set(words[i + n:i + n + 2] + words[max(0, i - 1):i])
                    out.append((sid, rule, bool((STRONG_CUES if sid in EXAMS else CUES) & near), i))
                    i += n - 1
                    break
            i += 1
        return out

    def _counts(self, sid, rule, cue, listed) -> bool:
        return sid in self.universe and (rule == "anywhere" or listed and (rule == "local" or cue))

    def article(self, title: str, url: str, organisations: str, listed: bool) -> dict[str, str]:
        """stock_id -> 'title' (named in the title or link) or 'mention' (only among the organisations)."""
        found, heads = {}, [title_words(title), link_words(url)]
        advice = any(BROKER_CUES & set(t.split()) for t in heads)
        for text in dict.fromkeys(heads):
            hits = self.scan(text)
            for sid, rule, cue, at in hits:
                if not self._counts(sid, rule, cue, listed):
                    continue
                if advice and sid in BROKERS and (at > 0 or len(hits) > 1):
                    continue             # 'Buy X, says Motilal Oswal' is about X
                found[sid] = "title"
        extra = set()
        for org in (organisations or "").split(";"):
            for sid, rule, cue, _ in self.scan(normalise(org)):
                if self._counts(sid, rule, cue, listed) and sid not in EXCHANGES_AND_PRESS and not (advice and sid in BROKERS):
                    extra.add(sid)
        extra -= set(found)
        if len(extra | set(found)) <= MAX_LISTED:
            found.update({s: "mention" for s in extra})
        for twin, main in self.twins.items():
            if main in found:
                found[twin] = found[main]
        return found


def load_names(path) -> pd.DataFrame:
    return pd.read_csv(path, dtype=str, keep_default_na=False, na_values={"from": [""], "until": [""]})
