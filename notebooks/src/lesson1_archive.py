# %% [markdown]
# # Lesson 1: Is the archive of company announcements complete enough to test on?
#
# *india-text-signal · lesson 1 · January 2011 to November 2026 · no return is used*
#
# The project asks whether the text of company announcements tells us something about next week's returns that prices
# do not. Before that question can be asked, the text itself must be trusted. A missing file and a quiet day look the
# same unless they are told apart, and if gaps were read as "no news", every later result would be unreliable.
#
# This notebook therefore reads the announcements file inside each daily NSE archive already held on Drive, ties each
# filing to a stock, and applies four rules written down beforehand. **It loads no price and no return.** Traded value
# is used only to select the 200 most traded stocks, exactly as in the last project.
#
# **Run time.** No GPU is needed. The first run reads about four thousand archives from Drive and may take an hour or
# more. It saves its work after each half-year, so after a disconnect simply run all cells again.

# %% [markdown]
# ## Written down before running (full text in `docs/PLAN.md`, 22 December 2026)
#
# | | Claim | Passes if |
# |---|---|---|
# | **L1a** | The archive has few gaps | At least 98% of sessions have a usable file, and at least 95% in every year |
# | **L1b** | Filings can be tied to stocks | At least 95% of filings are matched |
# | **L1c** | The largest stocks file often enough | In every year from 2016, on an average day, at least 60% of the top 100 have filed within the last five sessions |
# | **L1d** | The reader splits the file correctly | Of 200 filings checked by hand, at least 190 have the right stock and the right text |
#
# The source is accepted only if all four pass. If L1b or L1d fails, the reader may be repaired, and each attempt is
# logged. If L1a or L1c fails, the project stops and GDELT is assessed before any return is examined.

# %%
# ---- settings ----
DRY_RUN = False                          # True: run on an artificial archive with planted faults, no Drive needed
CHECKED = ''                             # once you have read the 200 filings, the code shown in section 4, e.g. 'a1b2c3'
WRONG = []                               # the numbers of the filings you judged wrong, e.g. [12, 87]
DATA = '/content/drive/MyDrive/india-ml-vs-factors-data'
NB_VERSION = '2026-12-22b'               # must match textsignal.NOTEBOOK_VERSIONS['lesson1']

# %%
import os, sys, subprocess
IN_COLAB = 'google.colab' in sys.modules
if IN_COLAB:
    if not DRY_RUN:
        from google.colab import drive
        drive.mount('/content/drive')
    for repo in ('india-text-signal', 'nn-market-geometry', 'india-ml-vs-factors'):
        path = f'/content/{repo}'
        if not os.path.isdir(path):
            subprocess.run(['git', 'clone', '-q', f'https://github.com/mriganksahi-beep/{repo}.git', path], check=True)
        subprocess.run(['git', '-C', path, 'pull', '-q'], check=True)
    # forget any project code loaded earlier in this session, so the code just pulled is what runs
    for _m in [m for m in sys.modules if m.split('.')[0] in ('textsignal', 'nmg', 'imvf')]:
        del sys.modules[_m]
    ROOT = '/content/india-text-signal'
else:
    ROOT = os.path.abspath(os.path.join(os.getcwd(), '..')) if os.path.basename(os.getcwd()) == 'notebooks' else os.getcwd()
for p in (f'{ROOT}/src', f'{os.path.dirname(ROOT)}/nn-market-geometry/src', f'{os.path.dirname(ROOT)}/india-ml-vs-factors/src'):
    if p not in sys.path:
        sys.path.insert(0, p)
os.environ['IMVF_DATA_ROOT'] = DATA
import textsignal
if textsignal.NOTEBOOK_VERSIONS['lesson1'] != NB_VERSION:
    raise RuntimeError('This copy of the notebook is out of date. Close it and open the latest from GitHub: '
                       'https://colab.research.google.com/github/mriganksahi-beep/india-text-signal/blob/main/notebooks/lesson1_archive.ipynb')

import gc, html, tempfile
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib.pyplot as plt
from IPython.display import display, HTML
from nmg.universe import load_prices, select_universe
from textsignal import audit, link, store, synthetic

COMMIT = subprocess.run(['git', '-C', ROOT, 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True).stdout.strip()
pd.options.display.float_format = '{:.3f}'.format

# %% [markdown]
# ## 1. The stocks and the sessions
#
# The sessions come from the price data, so a day without an archive is seen as a gap rather than passed over. The
# universe is chosen each January and July from traded value over the preceding 126 sessions.

# %%
if DRY_RUN:
    START, END, TOP_N, TOP = '2016-01-01', '2017-12-29', 40, 20
    WORK = Path(tempfile.mkdtemp())
    synth = synthetic.make_archive(WORK)
    PR_DIR, TABLES, OUT = synth['pr_dir'], WORK / 'tables', Path(f'{ROOT}/results/lesson1_dry_run')
    light, spells = synth['prices'][['date', 'stock_id', 'turnover_inr']], synth['spells']
    light = light[light['stock_id'].isin(spells['stock_id'])]
    spans = link.symbol_spans(synth['prices'])
else:
    START, END, TOP_N, TOP = '2011-01-01', '2026-11-30', 200, 100
    PR_DIR, TABLES, OUT = Path(f'{DATA}/raw/pr'), Path(f'{DATA}/india-text-signal/announcements'), Path(f'{DATA}/india-text-signal/lesson1')
    light, spells = load_prices(columns=['date', 'stock_id', 'turnover_inr'])
    spans = link.load_symbol_spans(f'{DATA}/interim/prices.parquet')
OUT.mkdir(parents=True, exist_ok=True)
assert light['date'].max() >= pd.Timestamp(END), 'the price data end before the period under test'

picks, liq = select_universe(light, spells, END, TOP_N)
universe = audit.universe_days(picks, liq, START, END)
sessions = pd.DatetimeIndex(sorted(light.loc[light['date'].between(START, END), 'date'].unique()))
del light, liq; gc.collect()
print(f"{len(sessions):,} sessions from {sessions[0].date()} to {sessions[-1].date()}; "
      f"{universe['stock_id'].nunique()} stocks are ever in the top {TOP_N}")

# %% [markdown]
# ## 2. Read the archives
#
# Each archive's announcements file is split into filings. Notices from funds, mostly daily declarations of net asset
# value, are counted and set aside. The resulting tables contain announcement text, so they stay on Drive and are never
# committed, and this notebook does not save its outputs. If Drive fails repeatedly the cell stops with an error: run it
# again, and it continues from the last completed half-year.

# %%
store.build(PR_DIR, TABLES, START, END)
files = store.load(TABLES, 'files')
filings = link.link(store.load(TABLES, 'filings'), spans, store.load(TABLES, 'series'))
filings['content'] = audit.has_content(filings['category'], filings['text'])
filings['words'] = filings['text'].str.split().str.len()
print(f"{len(filings):,} records apart from {files['n_fund'].sum():,} fund notices")
display(filings['kind'].value_counts().rename('records').to_frame())

# %% [markdown]
# ## 3. The first three rules

# %%
table = audit.file_table(files, filings, universe, sessions)
cover = audit.covered(filings, universe, table)

def find_archive(d):
    return Path(PR_DIR) / str(d.year) / f'PR{d:%d%m%y}.zip'

sample_path = TABLES / f'hand_check_v{store.READER_VERSION}.parquet'
if sample_path.exists():
    check = pd.read_parquet(sample_path)
else:
    check = audit.attach_raw(audit.draw_check(filings), find_archive)
    check.to_parquet(sample_path, index=False)
assert len(check) == audit.N_CHECK, f'only {len(check)} filings could be drawn'
CODE = audit.sample_code(check)          # ties your answers to these 200 filings
if CHECKED and CHECKED != CODE:
    raise RuntimeError(f'Your answers belong to another sample (code {CHECKED}). Read the filings below again: their code is {CODE}.')
assert set(WRONG) <= set(check['id']), 'WRONG contains a number that is not in the list'
wrong = len(set(WRONG)) if CHECKED else None
v = audit.verdict(table, filings, cover, wrong, top=TOP)
display(v)
print(audit.decision(v))

# %% [markdown]
# ### Year by year (description, no verdict)
#
# *Missed headers* counts lines that look like the start of a filing but were not read as one. *With content* is a crude
# marker: the category is not a routine one, and at least twelve words follow the opening formula.

# %%
yearly = audit.by_year(table, filings, cover, top=TOP)
display(yearly)

fig, ax = plt.subplots(figsize=(8, 4))
for col, label, colour in [(f'top {TOP}: in 5 sessions', 'filed within five sessions', '#1f4e79'),
                           (f'top {TOP}: filed today', 'filed that day', '#5b9bd5'),
                           (f'top {TOP}: with content today', 'filed something with content that day', '#c55a11')]:
    ax.plot(yearly.index, yearly[col], marker='o', color=colour, label=label)
ax.axhline(audit.RULES['L1c'], color='grey', ls='--', lw=1, label='needed for the five-session measure, from 2016')
ax.set(ylim=(0, 1), ylabel=f'share of the {TOP} most traded stocks', title='How often the most traded stocks make announcements')
ax.set_xticks(yearly.index[::max(1, len(yearly) // 8)])
ax.legend(frameon=False, fontsize=8)
fig.tight_layout(); fig.savefig(OUT / 'coverage.png', dpi=150); plt.show()

# %% [markdown]
# ### Every session without a usable file
#
# These sessions are marked *unknown* in all later lessons, never *no news*. Below them are the files written on a later
# date than their own session, which count only from the session shown under *available*.

# %%
gaps = table.loc[~table['usable'], ['session', 'reason', 'n_records', 'universe_stocks']]
print(f"{len(gaps)} of {len(table):,} sessions have no usable file")
display(gaps.reset_index(drop=True))
late = table.loc[table['written_late'], ['session', 'written_at', 'available']]
print(f"{len(late)} files were written on a later date than their session")
display(late.head(40).reset_index(drop=True))
missed = files.loc[files['n_suspects'] > 0, ['session', 'n_suspects', 'suspects']]
print(f"{files['n_suspects'].sum():,} lines look like a missed header, in {len(missed)} files")
display(missed.sample(min(10, len(missed)), random_state=0).reset_index(drop=True))
print(f"{int(table['time_unknown'].sum())} files carry no usable time of writing and are treated as on time")
print('symbols that could not be identified, most frequent first:')
display(filings.loc[filings['kind'] == 'unmatched', 'symbol'].value_counts().head(20).rename('filings').to_frame())

# %% [markdown]
# ## 4. The hand check
#
# Below are 200 filings drawn at random, in equal numbers from each year. For each one, compare the grey box (the file as
# NSE wrote it) with the two lines above it (what the reader made of it). A filing is **wrong** if
#
# - the stock is not the company named in the box;
# - words of the text are missing, or belong to another filing; or
# - the text has been garbled by the reader. Spelling mistakes already in the grey box are NSE's and do not count.
#
# A missing category is not an error, because the category is then left inside the text. The *next record* line shows
# where the following filing begins. When you have read them all, enter the numbers of the wrong ones in `WRONG` in the
# settings cell, set `CHECKED` to the code printed below, and run all cells again. The same 200 filings are drawn every time.

# %%
def card(r):
    e = lambda s: html.escape(str(s))
    return (f"<div style='margin:14px 0;font-size:13px'><b>{r.id}. {r.session.date()} · {e(r.company)} · symbol {e(r.symbol)} "
            f"→ {e(r.stock_id)}</b><br>category: <i>{e(r.category) or '(none)'}</i><br>text: {e(r.text)}"
            f"<pre style='background:#eee;color:#222;white-space:pre-wrap;padding:6px;margin:4px 0'>{e(r.raw)}</pre>"
            f"<span style='color:#888'>next record: {e(r.next_record)}</span></div>")

print('code of this sample:', CODE)
display(HTML(''.join(card(r) for r in check.itertuples())))

# %% [markdown]
# ## 5. Save the results
#
# Only counts and shares are written to `RESULTS.md`. It contains no announcement text and can be committed.

# %%
report = f"""# Lesson 1 results ({'artificial archive' if DRY_RUN else 'NSE data'})

Commit `{COMMIT}`, reader version {store.READER_VERSION}, run {pd.Timestamp.now():%Y-%m-%d %H:%M}. No return was used.

## Verdict

{v.to_markdown(index=False, floatfmt='.3f')}

**{audit.decision(v)}**

## By year

{yearly.to_markdown(floatfmt='.3f')}

## Records

{filings['kind'].value_counts().rename('records').to_frame().to_markdown()}

## Sessions without a usable file

{gaps.assign(session=gaps['session'].dt.strftime('%Y-%m-%d')).to_markdown(index=False, floatfmt='.0f') if len(gaps) else 'None.'}
"""
(OUT / 'RESULTS.md').write_text(report)
table.drop(columns='suspects').to_csv(OUT / 'sessions.csv', index=False)
print('saved to', OUT)
print(audit.decision(v))
