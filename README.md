# Does the text of Indian company announcements add to what prices already say?

*Mrigank Shekhar Sahi · Research in progress, begun December 2026 · Carried out independently, in my own time*

This project asks whether company announcements and news, read by language models, help to rank India's most traded stocks by their return over the following week, beyond what their prices already show. It follows from [nn-market-geometry](https://github.com/mriganksahi-beep/nn-market-geometry), which found that a model of prices ranks these stocks with real but modest skill, and that what it lacked was new information rather than flexibility.

Every hypothesis and the rule for confirming it are written in the [research log](docs/PLAN.md) before the code that tests it.

| Lesson | Question | Status |
|---|---|---|
| 1 | Is the archive of announcements complete enough to test on? | **No, under the rules set in advance.** Company filings are absent from the source for most of 2022 ([results](results/lesson1/RESULTS.md)). A second source, GDELT, is assessed next |
| 1b | Is GDELT, a record of online news, a usable source instead? | In progress. Supply and coverage pass; two checks by hand found too many articles about the wrong company (85.5% and 89.0% right, against the 90% needed), so the matching has been narrowed and is to be checked a third time |

No announcement text, no news text and no market data are published here; see the [data notice](DATA_NOTICE.md). The code and documents were written with Claude (Anthropic) working under my direction. The research questions, the decisions at each step and the conclusions are mine.

Released under the MIT licence ([LICENSE](LICENSE)). Nothing here is investment advice.
