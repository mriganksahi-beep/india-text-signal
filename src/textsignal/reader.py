"""Read NSE's daily announcements file into one row per record.

Each record starts with a header, ``company, gap, SYMBOL, colon``, and may run over several lines. The layout
changed over the years, and four features of it need care:

1. **The gap.** Four spaces separate company and symbol in most years; in recent files it is one space. A one-space
   header is accepted only if the symbol is known, the name ends like a company's or the symbol is repeated in the
   text, since ordinary sentences can also contain a capitalised word and a colon.
2. **The colon.** Usually `` : ``, but clarifications in 2016-2018 use ``:`` or ``: ``.
3. **The category.** ``Press Release``, ``Outcome of Board Meeting`` and so on stand before the text. From about 2013
   to 2018 the category was inserted 13 characters after the start of the symbol, which cuts through the first
   words and prints the letter at the cut twice: ``INFY : InfosyPress Releaseys Limited has informed``. ``split_category`` undoes this.
4. **The repeated symbol.** From about 2019 the text begins ``CATEGORY SYMBOL : Company has informed``.

Nothing here looks at a price.
"""
from __future__ import annotations

import hashlib
import html
import io
import re
import struct
import time
import zipfile
import zlib
from datetime import datetime
from pathlib import Path

import pandas as pd

SYMBOL = r"[A-Z0-9][A-Z0-9&\-_*.]*"
WIDE = re.compile(rf"^\s?(\S.*?)\s{{4,}}({SYMBOL})(\s*:\s?)(.*)$")
NARROW = re.compile(rf"^\s?(\S.{{2,150}}?) {{1,3}}({SYMBOL})( : )(.*)$")
COMPANY_END = re.compile(r"(?i)(limited|ltd\.?|fund|trust|bank|plc|corporation|company|etf|reit|invit)\)?$")
FUND = re.compile(r"(?i)mutual fund|\bMF\b|\bETF\b|exchange traded|\bBeES\b|\bFMP\b")
# capitalised words that stand before a colon in ordinary text; some are also symbols
NOT_ALONE = set("DIN CIN PAN ISIN BSE NSE NOTE DATE TIME VENUE PLACE SUB SUBJECT REF RE URL GST GSTIN LLPIN TEL FAX EMAIL WEBSITE "
                "SYMBOL SCRIP CODE NAME ADDRESS".split())
INSERT_AT = 13                           # characters after the start of the symbol at which the category was inserted

# Categories seen in the survey files; used only where the company's name cannot show where the category ends.
CATEGORIES = sorted("""
Acquisition
Address Change
AGM/Book Closure
Allotment of Securities
Amalgamation/Merger
Analysts/Institutional Investor Meet/Con. Call Updates
Annual General Meeting
Annual General Meeting Updates
Appointment
Appointment of Chairman and Managing Director
Appointment of Managing Director
Board Meeting Adjourned
Board Meeting Intimation
Book Closure
Cessation
Change in Auditors
Change in Company Secretary/Compliance Officer
Change in Director(s)
Change in Directors/ Key Managerial Personnel/ Auditor/ Compliance Officer/ Share Transfer Agent
Change in Management
Clarification
Clarification - Financial Results
Copy of Newspaper Publication
Corporate Insolvency Resolution Process
Credit Rating
Daily Buy-Back of equity shares
Declaration of NAV
Disclosure of material issue
Disclosure under SEBI Takeover Regulations
Dividend
ESOP/ESOS/ESPS
Extension of Annual General Meeting
Financial Result Updates
Financial Results Updates
General Updates
Investor Presentation
Issue of Securities
Limited Review Report
Loss of Share Certificates
Loss/Duplicate-Share Certificate-XBRL
Monitoring Agency Report
Outcome of Board Meeting
Preferential issue
Press Release
Reasons for Delayed/Non-submission of Financial Results
Record Date
Reply to Clarification Sought
Resignation
Resolutions passed by Postal Ballot
Shareholders meeting
Suspension of Trading
Trading Window
Update-Acquisition/Scheme/Sale/Disposal-XBRL
Updates
Alteration Of Capital and Fund Raising-XBRL
Notice Of Shareholders Meetings-XBRL
Outcome of Board Meeting-XBRL
Related Party Transactions
Reply to Clarification- Financial results
Resignation of Independent director
Resignation of Director
Appointment of Director
Code of Conduct under SEBI(PIT) Reg., 2015
Allotment of ESOP/ESPS
Disclosure under Insider Trading Regulation
Discl. under SEBI Insider Trading and Takeover Regulation
Dividend Updates
Awarding or Bagging of Orders/Contracts-XBRL
Bagging/Receiving of orders/contracts
Utilisation of Funds
Acquisition (including agreement to acquire)-XBRL
Acquisition-XBRL
Acquisition of 'to be incorporated companies'-XBRL
Postal Ballot Updates
Notice of Postal Ballot
Trading Window-XBRL
Certificate under SEBI (Depositories and Participants) Regulations, 2018
ESOPs/ESOS/ESPS
ESOPs/ESOS
Publish Audited Results
Registrar & Share Transfer Agent Update
Corrigendum
Reappointment
News Clarification
Analysts Meet
Date of payment of dividend
Meeting Updates
Structural Digital Database
Defaults on Payment of Interest/Principal
Board meeting Cancelled
Scheme of Arrangement
Extraordinary General Meeting Updates
Public Announcement - Buyback of Shares
Post Offer Public Announcement
Regulation 44(3) of SEBI (LODR), Reg., 2015
Statement of deviation(s) or variation(s) under Reg. 32
Giving guarantees/indemnity/ becoming a surety for third party
Appointment of Company Secretary/Compliance Officer
Appointment of Chief Financial Officer
Resignation of Company Secretary/Compliance Officer
Resignation of Statutory Auditor
Qualified Institutional Placement
Open Offer
Buyback
Name Change
Change in Financial Year
Court Convened Meeting Updates
Demise
Stock Split
Variation in financial results
Rights Issue
Voluntary Delisting
Offer for sale
Sale or disposal
Symbol Change
Integrated Filing- Financial
Public Announcement-Open Offer
Public Announcement
""".strip().splitlines(), key=len, reverse=True)

COLUMNS = ["order", "line", "company", "symbol", "category", "category_how", "text", "fund", "raw"]


def _starts(text: str, prefix: str) -> bool:
    return text[:len(prefix)].lower() == prefix.lower()


def _listed(text: str) -> str:
    """The longest known category that starts ``text``, or ''."""
    return next((c for c in CATEGORIES if _starts(text, c)), "")


def _plausible(category: str) -> bool:
    """Could these words be a category? A list of sentence words shows that the cut fell inside the text."""
    if category in CATEGORIES:
        return True
    return (4 <= len(category) <= 110 and category[0].isupper() and category.count(".") <= 2
            and not re.search(r"(?i)\b(exchange|informed|submitted|sought|intimated|pursuant|kindly|please|dear)\b|\b(from|of|to|the|by|and)$",
                              category))


def split_category(body: str, company: str, symbol: str, sep: str = " : ") -> tuple[str, str, str]:
    """Separate a record's category from its text. Returns (category, text, how).

    ``how`` records which layout was recognised: 'symbol' (category, symbol, colon), 'before' (category, then the
    company's name), 'inserted' (category inside the first words), 'listed' (a known category starts the body), or
    'none' (no category found: the whole body is kept as text, so nothing is lost).
    """
    lead = len(body) - len(body.lstrip(" "))
    body = body.strip("\r\n ")
    m = re.match(rf"^(.{{2,120}}?)\s+{re.escape(symbol)}\s*: ?(.*)$", body, flags=re.S)
    if m and _plausible(m[1].strip()):
        return m[1].strip(), m[2].strip(), "symbol"
    # the first words of the text are the company's name or, in clarifications, "The Exchange"
    openings = list(dict.fromkeys([company.strip(), re.sub(r"\s+", " ", company).strip(), "The Exchange has", "The Exchange had"]))
    low, start = body.lower(), _listed(body)
    k = max(0, INSERT_AT - len(symbol) - len(sep) - lead)
    if k > 0 and not start and body[k:k + 1].isupper():
        cuts = []
        for opening in openings:
            head, tail = opening[:k], opening[k - 1:]    # the letter at the cut is printed twice
            if not tail.strip() or not _starts(body, head) or _starts(body, opening):
                continue
            at = low.find(tail[:12].lower(), k + 1)
            while k < at <= k + 110:
                if _plausible(body[k:at].strip()):
                    cuts.append((body[k:at].strip() not in CATEGORIES, at))
                at = low.find(tail[:12].lower(), at + 1)
        if cuts:                                         # a known category first, then the earliest cut
            at = min(cuts)[1]
            return body[k:at].strip(), (body[:k - 1] + body[at:]).strip(), "inserted"
        c = _listed(body[k:])                            # the text opens with neither: rely on the list
        if c:
            return c, (body[:k - 1] + body[k + len(c):]).strip(), "inserted"
    at = min((a for a in (low.find(o[:25].lower()) for o in openings) if a > 2), default=0)
    before = body[:at].strip()
    if before and _plausible(before) and not (start and len(before[len(start):].split()) >= 3):
        return before, body[at:].strip(), "before"
    if start:
        return start, body[len(start):].strip(" :"), "listed"
    return "", body, "none"


def _header(line: str, known: set[str]):
    """The match for a record's first line, or None. See the module's notes 1 and 2."""
    for pattern in (WIDE, NARROW):
        m = pattern.match(line)
        if not m or ":" in m[1]:
            continue
        company_like = bool(COMPANY_END.search(m[1]))
        repeated = bool(re.search(rf"\s{re.escape(m[2])}\s*: ", m[4][:140]))
        if m[2] in NOT_ALONE and not (repeated or company_like and m[2] in known):
            continue
        if pattern is WIDE or company_like or repeated or m[4].startswith("Declaration of NAV") or (m[2] in known and _listed(m[4])):
            return m
    return None


def _looks_missed(line: str, known: set[str]) -> bool:
    """Does a line that was not read as a header look like one?"""
    for m in re.finditer(rf"(?:^|\s)\"?({SYMBOL})\"?\s*:\s*(.*)", line[:200]):
        if m.start(1) > 2 and (m[1] in known and m[1] not in NOT_ALONE or _listed(m[2])):
            return True
    return bool(re.search(rf"(?i)\b(limited|ltd\.?)\s+\"?{SYMBOL}\"?\s*:", line[:160]))


def parse_announcements(text: str, known: set[str] = frozenset()) -> tuple[pd.DataFrame, list[str]]:
    """All records of one file, and the lines that look like a header but were not read as one.

    ``known``: symbols trading that day, used to recognise one-space headers.
    """
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    rows, suspects, cur = [], [], None
    for i, line in enumerate(lines):
        if i == 0 and line.upper().startswith("COMPANY NAME"):
            continue
        m = _header(line, known)
        if m:
            cur = {"line": i + 1, "company": m[1].strip(' "'), "symbol": m[2], "sep": m[3], "body": [m[4]], "raw": [line]}
            rows.append(cur)
            continue
        if line.strip() and cur is not None and _looks_missed(line, known):
            suspects.append(line)
        if cur is not None:
            cur["body"].append(line)
            cur["raw"].append(line)
        elif line.strip():
            suspects.append(line)        # text before the first header belongs to no record
    out = []
    for n, r in enumerate(rows):
        body = "\n".join(r["body"])
        fund = is_fund(r["company"], body)
        # fund notices are only counted, so their text is left as it stands
        category, txt, how = ("", body, "fund") if fund else split_category(body, r["company"], r["symbol"], r["sep"])
        out.append({"order": n, "line": r["line"], "company": r["company"], "symbol": r["symbol"], "category": category,
                    "category_how": how, "text": re.sub(r"\s+", " ", html.unescape(txt)).strip(), "fund": fund, "raw": "\n".join(r["raw"]).rstrip()})
    return pd.DataFrame(out, columns=COLUMNS), suspects


def _member(z: zipfile.ZipFile, stem: str) -> zipfile.ZipInfo | None:
    """The archive member whose name is ``stem`` followed by a date, e.g. An150222.txt or an15052026.txt."""
    hits = [i for i in z.infolist() if re.fullmatch(rf"(?i){stem}\d{{6}}(\d{{2}})?\.(txt|csv)", i.filename.split("/")[-1])]
    return hits[0] if hits else None


def _member_date(info: zipfile.ZipInfo) -> pd.Timestamp:
    digits = re.search(r"(\d{6,8})\.", info.filename).group(1)
    return pd.to_datetime(digits, format="%d%m%Y" if len(digits) == 8 else "%d%m%y")


def _decode(raw: bytes) -> str:
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("latin-1")


def traded_series(z: zipfile.ZipFile) -> dict[str, set[str]]:
    """symbol -> the series it traded in that day, from the archive's own price and SME files."""
    out: dict[str, set[str]] = {}
    for stem in ("pd", "sme"):
        info = _member(z, stem)
        if info is None:
            continue
        for row in _decode(z.read(info)).splitlines()[1:]:
            f = [c.strip().strip('"') for c in row.split(",")[:3]]
            if len(f) == 3 and f[2]:
                out.setdefault(f[2], set()).add("SME" if stem == "sme" else f[1])
    return out


def is_fund(company: str, body: str) -> bool:
    """A notice from a mutual fund or an exchange-traded fund, judged by its name or by being a value declaration."""
    return bool(FUND.search(company)) or "Declaration of NAV" in body[:60]


def read_bytes(path: Path | str, tries: int = 4, pause: float = 2.0) -> bytes:
    """The file's bytes. Google Drive sometimes fails for a moment, so a failed read is tried again; if it goes on
    failing the error is raised. It must never be mistaken for a gap in the archive."""
    for n in range(tries):
        try:
            return Path(path).read_bytes()
        except OSError:
            if n == tries - 1:
                raise
            time.sleep(pause * (n + 1))


def read_archive(path: Path | str, pause: float = 2.0) -> dict:
    """One day's PR archive: its records, and what is known about the file itself.

    status is 'ok', 'no announcements file', 'wrong date' (the file inside belongs to another day), or
    'unreadable' (the archive itself is damaged). ``written_at`` is the time recorded for the announcements file
    inside the archive, ``digest`` a fingerprint of its text.
    """
    path = Path(path)
    session = pd.to_datetime(path.stem[2:8], format="%d%m%y")
    res = {"session": session, "status": "ok", "written_at": pd.NaT, "records": pd.DataFrame(columns=COLUMNS),
           "suspects": [], "series": {}, "digest": ""}
    data = read_bytes(path, pause=pause)
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            info = _member(z, "an")
            if info is None:
                res["status"] = "no announcements file"
                return res
            try:
                res["written_at"] = pd.Timestamp(datetime(*info.date_time))
            except ValueError:
                pass                     # a zip entry may carry an empty date
            if _member_date(info) != session:
                res["status"] = "wrong date"
                return res
            text = z.read(info)
            res["digest"] = hashlib.sha256(text).hexdigest()[:16]
            res["series"] = traded_series(z)
    except (zipfile.BadZipFile, zlib.error, struct.error, EOFError, ValueError, RuntimeError, NotImplementedError, IndexError) as e:
        res.update(status=f"unreadable: {type(e).__name__}", series={}, digest="")
        return res
    res["records"], res["suspects"] = parse_announcements(_decode(text), set(res["series"]))
    return res
