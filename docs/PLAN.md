# Research log and plan

**Question.** Does the text of company announcements, read by language models, add predictive information for Indian stocks beyond what prices already give?

This file is written before any project code. Hypotheses and confirmation rules are fixed here before each lesson runs. Later changes are added as dated entries; earlier entries are not rewritten.

Status: **in force from its first commit, 22 December 2026.**

---

## 1. Design common to all lessons

### 1.1 Data

- **Text.** The daily announcements file (`An*.txt`) inside NSE's PR archive, already downloaded by `india-ml-vs-factors`. Nothing new is scraped.
- **Prices, membership and costs.** The `imvf` data layer, unchanged.
- **Universe.** The 200 most traded point-in-time Nifty 500 members, chosen each January and July exactly as in `nn-market-geometry`. The "top 100" are those with selection rank 1 to 100.
- **Baseline.** The frozen price signal (the "stack") of `nn-market-geometry`, unchanged.
- **Target.** The five-session forward return, entered one session after the signal.
- **Yardstick.** The daily Spearman rank correlation (IC), with a circular block bootstrap of 60-session blocks and 2,000 resamples.

### 1.2 Periods

| Period | Use |
|---|---|
| 2011–2015 | Trains the text score |
| 2016–2020 | Development. Tests of text added to price begin in 2017, so that the weights come from earlier years only |
| 2021–November 2026 | Sealed. Opened once, after the freeze |

The sealed block is unseen **for text**, not for prices: 2021–2023 was used to develop the price signal and 2024–2026 to test it. The two halves will be reported separately as well as together. Until the block is opened, no text feature may be compared with any return in it. Counting filings there is allowed, because it involves no return.

The live paper-trading record is the final judge.

### 1.3 Timing

The daily file closes after 4 pm and does not time individual filings. The rule must therefore apply to whole files.

**Rule.** The decision point is the evening of session *t*, after that day's file has been written. The signal may use the files of session *t* and earlier. The trade is made at the close of session *t*+1, almost a full day later.

- A file written after midnight at the end of its session, or later, counts only from the session that follows its writing.
- This replaces the project's first wording, "anything published after 3:30 pm counts from the next session". That wording protected against trading on text before it was public. The new rule gives the same protection, because no trade happens until the next session's close.

### 1.4 Language models

- The model that carries a verdict must have a knowledge cutoff before the year it reads. ChronoBERT and ChronoGPT, which are issued in yearly versions, are the candidates; the version for year *Y* is the one trained on text up to the end of *Y*−1.
- A modern model may be reported for comparison, with company names masked. It cannot carry a verdict.
- Model licences are checked and recorded before use.

### 1.5 Discipline

1. Hypotheses and rules are entered here before code.
2. Every notebook first runs on synthetic data with a planted answer, and on synthetic data with nothing planted.
3. An independent reviewer reads the code before any run on real data.
4. Null results are reported in full.
5. No announcement text or raw NSE file is committed to the repository. Only code, counts and results are published.

### 1.6 What was already known when this plan was written

On 22 December 2026, 20 daily files were opened to survey the source: 16 from February or May, when many results are filed, and 4 from quieter months. Only filings were counted; no return was examined. The survey found:

- announcement text present on every sampled day from 2010 to 2026, in files written between 4:11 and 4:51 pm;
- one defective day, 15 September 2022, whose file held almost only fund notices;
- filings by 20 to 48 of the 100 most traded stocks on each usable day from 2016 onwards;
- short text, with a median of 15 to 45 words;
- in some files from 2013 to 2018, the filing's category printed inside the company's name, which the reader must repair.

The thresholds in Lesson 1 were therefore set with this sample in view.

---

## 2. Lesson 1: is the archive complete enough to test on?

**Why this comes first.** A missing file and a quiet day look the same unless they are told apart. If gaps were read as "no news", every later result would be unreliable.

**No return is loaded in this lesson.**

### Definitions

- **Session:** a trading day in the price data, January 2011 to November 2026.
- **Filing:** one record in the daily file, excluding notices from mutual funds and exchange-traded funds, from issuers whose symbol trades only as debt or another non-equity series, and from companies on NSE's separate platform for small firms (SME).
- **Universe stock:** a member of the point-in-time top 200 on that session.
- **Usable file:** a file that is present, belongs to its session, and contains filings by at least five different universe stocks.
- **Matched filing:** a filing whose symbol, read as of its date, leads to a `stock_id` in the price data. Suspended companies count in the total. A symbol that cannot be identified at all counts as unmatched.
- **Coverage in five sessions:** a stock counts as covered on session *t* if it has at least one filing in the files of sessions *t*−4 to *t*. An unusable file contributes no filings, so gaps lower the measure rather than flatter it.

### Hypotheses and rules

| | Claim | Passes if |
|---|---|---|
| **L1a** | The archive has few gaps | At least 98% of sessions have a usable file, and at least 95% in every single year |
| **L1b** | Filings can be tied to stocks | At least 95% of filings are matched |
| **L1c** | The largest stocks file often enough | In every year from 2016, on an average day, at least 60% of the top 100 have filed within the last five sessions |
| **L1d** | The reader splits the file correctly | Of 200 matched filings, drawn at random in equal numbers from each year and checked by the author against the raw file, at least 190 have the right stock and the right text |

**Verdict.** The source is accepted only if all four pass. If L1b or L1d fails, the reader may be repaired and rerun, and each attempt is logged. If L1a or L1c fails, the project stops and GDELT is assessed before any return is examined.

### Reported without a verdict

- Filings per stock and per year, by type of filing.
- The share of filings with real content, as opposed to routine notices.
- The time each file was written. A file written after its own session's date is treated as available only from the session after it was written.
- Lines that look like the start of a filing but were not read as one, because a check of filings that were found cannot reveal filings that were missed.
- A list of every unusable session. These are marked *unknown*, never *no news*.

### Dry run

Synthetic daily files are built with known filings and with planted faults: a missing file, a file holding only fund notices, a category printed inside a company name, a renamed symbol, a filing that runs over several lines, and the change of layout in recent years, in which the gap before the symbol shrinks from four spaces to one. The reader must recover every filing and flag every fault.

---

## 2b. Lesson 1b: is GDELT a usable source of news about these stocks?

*Written on 22 December 2026, before any GDELT data had been seen.*

**Why this lesson.** Lesson 1 rejected the archive of announcements, and the consequence fixed in advance was to assess GDELT. GDELT is a free, continuous record of the world's online news. For each article it gives the time it was seen, the website, the link, the organisations named, the themes and a tone score. It does not give the article's text, and it has given the title only since September 2019.

**No return is loaded in this lesson.**

### What is collected, and what is tested

News is collected in three layers, because the layers can enter a ranking in different ways.

| Layer | How it can rank stocks | Role |
|---|---|---|
| **Company:** articles naming the company | Directly, since it differs from stock to stock | The main test |
| **Theme:** six themes fixed below | Only when multiplied by each stock's exposure to the theme | A later lesson of its own |
| **Market:** all business news from the listed Indian websites | Not at all by itself: one number shared by every stock leaves their order unchanged | A yardstick, so that a company's news is measured against that day's average |

**The six themes**, fixed now so that none can be chosen by its result: crude oil; the rupee; RBI interest rates; technology spending in the United States; United States drug regulation; China and metals. Exposure will be measured from past data only. No other theme is tested in this project without a dated amendment.

### Definitions

- **Period:** sessions from March 2015 to November 2026. GDELT's present format begins in February 2015.
- **Listed websites:** the fixed list of Indian news websites in `textsignal.gdelt.SITES`.
- **Day of an article:** the time at which GDELT first saw it, in Indian time. An article seen after 8 pm belongs to the next session. An article seen on a day without trading belongs to the next session.
- **Company names:** taken from the company's own filings as they stood at the time, with common short forms. The author approves the list of short forms before coverage is measured, and it is then fixed.
- **Attributed article:** an article in which GDELT names the company, or whose title or link contains its name. If the name is also an ordinary word or belongs to other firms abroad, the article must come from a listed website or mention India.
- **Sampled weeks:** one week from each quarter, drawn at random with a fixed seed, so that the cost stays within the free allowance. G2 to G4 use these weeks; G1 uses every session.

### Hypotheses and rules

| | Claim | Passes if |
|---|---|---|
| **G1** | The source is continuous | On at least 98% of sessions, and at least 95% in every year, the listed websites supply at least a quarter of their usual number of articles (the median of the 41 surrounding sessions) |
| **G2** | The largest stocks are covered | In every year from 2016, in the average sampled week, at least 60% of the top 100 have an attributed article |
| **G3** | The articles concern the right company | Of 200 attributed articles drawn in equal numbers from each year and checked by the author, at least 180 are about the company named |
| **G4** | There are words to read | In every year from 2016, at least 80% of attributed articles have a title, or a link containing at least four words |

**Verdict.**

- If all four pass, GDELT becomes the main source.
- If only G3 fails, the matching may be repaired and rerun on a new sample. Each attempt is logged.
- If only G4 fails, GDELT may be used for attention and its own tone score, but not for a language model.
- If G1 or G2 fails, GDELT is rejected as the main source. The author then decides, in a dated amendment and still before any return is examined, whether to stop or to use the announcements for the years in which they are complete.

### Reported without a verdict

- Coverage of the top 200, and the share of articles that go to the ten most covered companies. Attention that merely measures size would show here.
- The number of articles from each listed website by year. A rise may mean more websites, not more news.
- Repeated articles: the same title on several websites.
- The share of the 200 checked articles that only report a move in the share price. Such articles tell us what the chart already shows.

### Setup check

Before the lesson's code is written, one short notebook asks BigQuery what the queries would cost, which is free, and counts the articles from the listed websites on two single days. It looks at no company. Its purpose is to fix the technical design, not the rules above.

### Consequence for the periods

If GDELT is accepted, the text score can be trained only from March 2015, and titles exist only from September 2019. The development years would then be shorter, and the periods in section 1.2 must be amended before Lesson 2.

---

## 3. Later lessons, in outline

Each receives its own full entry here before it is coded.

| Lesson | Question | Returns used |
|---|---|---|
| 2 | Does the language model read filings as an analyst does? Judged against about 300 filings from 2011–2020, labelled by the author without sight of returns, and against a simple word list | None |
| 3 | Does one text score rank next week's returns by itself? | 2011–2020 |
| 4 | Does it improve the frozen price signal? Two main tests: top 200 and top 100 | 2016–2020 |
| 5 | Does any gain survive costs, under the existing trading rule with no new search? | 2017–2020 |
| Freeze and sealed test | Does it hold on 2021–2026? | Opened once |

The text score has four parts, fixed in kind now and in detail before Lesson 3: tone, type of event, unusual filing activity, and whether a recent price move came with news.

---

## 4. Decisions taken by the author, 22 December 2026

| | Decision | Choice |
|---|---|---|
| A | When a day's file counts | The evening of its own session, with the trade at the next session's close (section 1.3) |
| B | The sealed block | 2021 to November 2026 (section 1.2) |
| C | Use of the archive already held | Used for this private analysis while written permission is sought from NSE. Nothing new is scraped for this project, and no text is published |

## 5. Log

- **2026-12-22.** Source survey completed on 20 daily files. First draft of this plan written.
- **2026-12-22.** Decisions A, B and C taken. The definitions of Lesson 1 were made exact after a second look at the layout of the same 20 files. No return was examined and no further file was opened. Plan committed.
- **2026-12-22.** Lesson 1 code written and dry-run on an artificial archive: every planted filing and fault was recovered, and a deliberately poor archive was rejected. An independent review, made before any run on the full archive, found two blocking faults and eight lesser ones, all corrected:
  - a passing failure of Google Drive was recorded as a permanent gap; it is now retried, and if it persists the run stops;
  - some damaged archives stopped the program; they are now recorded as unreadable;
  - in roughly one filing in 200 the category was separated from the text at the wrong place;
  - ordinary lines containing a capitalised word and a colon could have been read as filings, and the count of missed filings was too weak;
  - a symbol whose shares first trade only later was left out of the total of L1b. It now counts as unmatched, as the definition requires;
  - copies of an archive made by Drive, files that repeat an earlier day, and files written a day late are now handled explicitly;
  - the notebook no longer saves its outputs, because the hand check displays announcement text;
  - the author's answers to the hand check are tied to the sample they judge.

  The rules and thresholds are unchanged. The review used the same 20 files as the survey. None of them falls in 2025, although the layout changed between February 2024 and May 2026, so that year deserves attention in the hand check.
- **2026-12-22.** **Lesson 1 run on the full archive: REJECTED.** L1a fails (93.9% of sessions usable against 98%; 18.1% in 2022 against 95%) and L1c fails (14.5% of the top 100 covered in 2022 against 60%). L1b passes (99.1% of filings matched). L1d was not carried out, because it can no longer change the verdict. No return was examined.
  - *Cause.* Of 240 unusable sessions, 203 form one unbroken stretch from 22 February to 16 December 2022. Others fall in 2023 (18), 2024 (13), 2025 (2), 2018 (2), 2015 (1) and 2012 (1). Six of the affected files, from 2018, 2022 (three), 2023 and 2024, were read directly. They hold fund notices and no company filings, and the board-meetings file beside each is empty. The fault is in the source, not in the reader. When filings return in December 2022 there is no backlog, so the missing ones are not recovered later.
  - *Setting 2022 aside would not rescue the source under these rules:* 2023 (92.7%) and 2024 (94.8%) also fall below 95%.
  - *What passes.* From 2011 to 2020, 99.8% of sessions are usable, and every year from 2016 except 2022 meets L1c.
  - *Also noted.* On an average day only 7% to 16% of the top 100 file anything with content, by the crude marker, in the years from 2016 other than 2022.
  - *Consequence, as fixed in advance:* the project does not go on to Lesson 2 with this source. GDELT is assessed next, before any return is examined.
- **2026-12-22.** Rules for Lesson 1b (GDELT) written before any GDELT data had been seen. The author chose to collect company, theme and market news together and to test company news first, and approved the six themes. That GDELT gives titles only from September 2019 was learned from its published documentation while the rules were being written.
- **2026-12-22.** **Setup check for Lesson 1b.** The listed websites supplied 5,390 articles on 9 March 2016 and 4,464 on 12 March 2025. In 2016 none had a title and 94% had a link of at least four words; in 2025 all had a title. One website, Business Standard, fell from 1,253 articles to 42. No company was looked at.
- **2026-12-22.** **Details of Lesson 1b fixed before any article about a company had been seen.** The four rules and their thresholds are unchanged. Each choice below either makes a definition exact or makes a rule harder to pass, except where stated.
  - *Articles collected:* only those from a listed website or mentioning a place in India. A foreign article that names a company without mentioning India is not counted. This can only lower G2.
  - *Themes are not collected now.* They account for more than half of the cost, and no rule of this lesson uses them. They will be collected for their own lesson.
  - *A sampled week* runs from Friday 8 pm to Friday 8 pm and has at least three sessions. One is drawn from each quarter with a fixed seed.
  - *G1* counts only each session's own day, not the weekend before it, which could otherwise hide a gap.
  - *Round-ups:* an article that merely lists more than five of our stocks among its organisations, without naming them in its title or link, is attributed to none of them.
  - *Brokers:* "Buy X, says broker Y" is attributed to X and not to Y.
  - *Names* are taken from the index provider's announcements and constituent list, not from the filings, because these already cover every member since 2010. Ordinary words used as names ("Titan", "Trent") need a listed website and a business word beside them. The list is `reference/company_names.csv`. The author approves it before coverage is measured, and it is then fixed.
  - *Two classes of shares in one company* (Tata Motors and its DVR shares) share the same news. This can raise G2 by at most one stock.
  - *Checking G3.* An article is right if the company named is the listed company and the article reports something about it. It is wrong if it concerns another firm, a parent or a namesake, or if the company appears only in passing.
  - *Also reported, without a verdict:* each website's share of the news by year, because the setup check showed that the mix changes.
- **2026-12-22.** **Independent review of Lesson 1b, before any article about a company was collected.** It found five blocking faults and nine lesser ones. All were corrected, and the changes that touch the rules are these.
  - *G1 is made stricter.* As first written, "usual" meant the median of the 41 surrounding sessions, so an outage of 21 sessions or more would have become its own idea of normal and passed unseen. A session must now also reach a quarter of the median of the whole period.
  - *Matching.* Possessives ("HDFC Bank's") had been lost or given to the wrong company, and names had been joined across commas ("HDFC, Bank of Baroda"). Website names at the end of titles are now ignored. Ordinary words used as names now always need a business word beside them, as stated above; an undisclosed exception was removed. About ninety names and blocked phrases were added.
  - *How well it does.* On 283 invented headlines chosen to be difficult, about 98% of attributions are right and about 91% of the companies named are found. The corrections were made with these headlines in view, so this is not an estimate of G3.
  - *"Local" names* need a listed website. A mention of India is not enough, which is stricter than the definition above.
  - *G4* counts only words made of letters.
  - *If G3 fails,* the first repair will be to use only articles that name the company in their title or link, since articles that merely list it among their organisations are the likeliest to mention it in passing. A repaired version is judged on 200 new articles, never on those already checked.
  - *One website added:* bqprime.com, a later name of bloombergquint.com. The setup check had used the list without it.
  - *Expected loss:* from November 2025 the name "Tata Motors" belongs to the commercial-vehicle company, which may not enter the universe until July 2026. Until then plain "Tata Motors" articles are attributed to no stock.
  - *Rehearsal.* The whole three-run procedure was carried out with an artificial price file and a stand-in for BigQuery.
- **2026-12-22.** **An outage in GDELT, met while Lesson 1b was collecting.** One sampled week, that of 23 June 2025, holds no article. The cause is a documented worldwide failure of GDELT's collection from 14 June to 2 July 2025 (arXiv:2611.11316). The program had treated an empty week as a failed download and stopped. It now accepts one if the daily counts, collected separately, also show no article on any of its seven days.
  - *How the week is counted.* It stays in the sample and counts as a week in which no stock has news. It is neither left out nor drawn again. Gaps therefore lower G2, as they lowered L1c in Lesson 1. This was decided when the number of articles found in each earlier week was known, but before the share of stocks covered had been calculated for any week.
  - *G1 on the counts already collected:* 99.4% of 2,910 sessions have a normal supply. The worst year is 2025, with 95.2% against the 95% needed: 12 of its 249 sessions fall in the outage. G1 passes, narrowly.
  - *Noticed in the counts, without a verdict:* the listed websites supplied about half as many articles in 2021 and 2022 as in the years before, and several of them almost disappear in those years. Any measure of attention must be taken relative to the day's total.
- **2026-12-23.** **Lesson 1b, first attempt: G3 fails.** At most 171 of the 200 checked articles (85.5%) are about the company named, against the 90% needed. G1, G2 and G4 pass. No return was examined.
  - *How the check was made.* A first run used example numbers, entered by mistake instead of judgements. It reported "ACCEPTED" and was discarded. Claude then listed 29 articles that were plainly wrong and the author accepted all of them. The other 171 were not all judged, so the true share is likely to be lower. This does not affect the verdict, since 21 errors are enough to fail.
  - *Where the errors lie.* 27 of the 29 are among the 120 articles in which GDELT merely lists the company among the organisations. Two are among the 80 that name it in the title or link.
  - *Repair, as fixed in advance:* only articles that name the company in their title or link are kept.
  - *Two further corrections*, for the two errors in titles and links: "Lt" before a rank or "Guv" is no longer read as Larsen & Toubro, and the name Maruti Rao is no longer read as Maruti Suzuki. Both can only remove attributions.
  - *Known when the repair was made:* on titles and links alone, G2 already stood at 68.0% in its worst year, 2025, against the 60% needed. G4 will be calculated again on the smaller set, and its value was not known.
  - *Second attempt.* It is judged on 200 new articles, none of them among the first 200. For this attempt the author judges every article, unless the 21st error is reached first.
  - *Independent review of the repair:* no blocking fault. The first attempt is now closed in the code, so it can be neither drawn again nor overwritten by oversight. The same story under another link could in principle appear in both samples; this is expected to concern about one article at most.
- **2026-12-24.** **Lesson 1b, second attempt: G3 fails.** 178 of the 200 checked articles (89.0%) are counted as about the company named, against the 90% needed. G1 (99.4%, worst year 95.2%), G2 (68.0% in its worst year, 2025) and G4 (99.0% in its worst year, 2016) pass. No return was examined. Report: `results/lesson1b/RESULTS_attempt2.md`.
  - *How the check was made.* The rule asked the author to judge every article. That did not happen in full. Claude listed the articles it thought wrong or doubtful. The author ruled on some of them and then deferred to Claude's recommendation. The remaining articles were not all judged by him.
  - *How firm the result is.* Of the 22 errors, 19 are clear under the written rule. Three (a court judgment, a message on a board, the result of a recruitment examination) could be argued either way, and without them the count would have been inside the limit of 20. They were counted as errors because a pass needs 180 articles confirmed as right, and because a mistaken pass would harm every later lesson while a mistaken failure costs one more sample. The author had judged three of the 22 as possibly relevant (68, 105 and 152); they concern an ordinary phrase, a foreign parent and a sister company, which the rule names as errors.
  - *Repair.* (1) Where GDELT gives a title, the title itself must name the company; the link is read only where there is no title. (2) Examination notices, market research reports, message boards and court documents are left out. (3) A broker counts only when its name opens the title without an opinion or a fund, or stands beside a business word or a word such as "SEBI", "fined" or "stake". (4) Until June 2023 plain "HDFC" counts only beside a word that belongs to the mortgage lender, since writers also used it for HDFC Bank. (5) "Colgate-Palmolive" counts only on a listed Indian website. (6) Sixteen phrases are blocked, such as "stock idea", "RRB NTPC" and "Infosys Prize", and "L&T Fin" is tied to L&T Finance.
  - *What the repair does to articles already checked:* 18 of the 22 errors go, and 5 of the 178 right ones are lost. The repair was made with these articles in view, so this is not an estimate of the next result. The four errors left are people who work or worked for the company, and a visit to its workers; no rule was written for them.
  - *Other data seen while repairing:* the titles of articles that the repair **removes** from one sampled week (9 November 2020), and the number kept. Seven of those articles are still kept for another stock they name. Their fingerprints are listed in the code, and they can never be drawn. In that week, counting every named stock and not only the top 200, attributions fall from 1,519 to 1,381, about 9%, and the stocks named from 357 to 345. News in Indian languages is lost where the title is in another script. G2 must therefore be passed again.
  - *Definition for the third attempt, fixed before its sample is drawn.* Right: the article reports something about the listed company, its subsidiaries or its products, including an entry in a list of stocks in the news, a recommendation, a comparison of rates or prices that includes it, an accident, a lawsuit, or a mere move in its share price. Wrong: another firm, a foreign parent, a namesake, a fund or a foundation; a company that is only a person's employer, a sponsor, a place, the giver of an opinion or one name in a market research report; an examination notice, a court document or a message board. An article that cannot be decided counts as wrong. This settles what "only in passing" meant in the entry of 22 December: entries in lists and comparisons now count as right, as they did in the second attempt, while employers, sponsors and opinion givers count as wrong.
  - *Conduct of the third attempt.* The author judges all 200 before Claude says anything about any of them.
  - *Independent review of the repair.* No fault in the code prevented the run. It corrected an earlier draft of this entry, which said that no article still kept had been seen. It also showed that the first version of the rules for examinations, market reports and brokers would have dropped real company news; these were narrowed. Known and accepted: some true "HDFC" news before July 2023 is lost, and the same story under another link could appear in two samples.
