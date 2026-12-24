# %% [markdown]
# # Lesson 1b: Is GDELT a usable source of news about these stocks?
#
# *india-text-signal · lesson 1b · March 2015 to November 2026 · no return is used*
#
# Lesson 1 rejected the archive of company announcements, because it is empty for most of 2022. The consequence fixed in
# advance was to assess a second source. GDELT records the world's online news: for each article it gives the time, the
# website, the link, the organisations named and a tone score. This notebook asks whether that record is continuous,
# whether it covers our stocks, whether the articles concern the right companies, and whether there are words to read.
#
# **It loads no price and no return.** Traded value is used only to select the 200 most traded stocks.
#
# **You will run it three times.**
#
# 1. The first run stops in section 2 and shows the list of company names. Read it, then enter its code in `NAMES_APPROVED`.
# 2. The second run collects the news, within the free allowance, and applies the first rules. Collected weeks are saved on
#    Drive, so nothing is paid for twice.
# 3. The third run comes after you have checked 200 articles by hand in section 6.

# %% [markdown]
# ## Written down before running (full text in `docs/PLAN.md`, section 2b)
#
# | | Claim | Passes if |
# |---|---|---|
# | **G1** | The source is continuous | On at least 98% of sessions, and 95% in every year, the listed websites supply at least a quarter of their usual number of articles |
# | **G2** | The largest stocks are covered | In every year from 2016, in the average sampled week, at least 60% of the top 100 have an attributed article |
# | **G3** | The articles concern the right company | Of 200 articles checked by hand, at least 180 are about the company named |
# | **G4** | There are words to read | In every year from 2016, at least 80% of attributed articles have a title, or a link of at least four words |
#
# If G1 or G2 fails, GDELT is rejected as the main source. If only G3 fails, the matching may be repaired. If only G4 fails,
# GDELT may be used for attention and tone but not for a language model.

# %%
# ---- settings ----
PROJECT = ''                             # your Google Cloud project ID, as in the setup notebook
NAMES_APPROVED = ''                      # the code shown in section 2, once you have read the list of names
CHECKED = ''                             # the code shown in section 6, once you have checked the 200 articles
WRONG = None                             # then the numbers of the articles that are NOT about the company named, e.g. [12, 87]; [] if none
PRICE_ONLY = []                          # the numbers of the articles that only report a move in the share price
ATTEMPT = 3                              # attempts 1 and 2 are closed; each new one draws 200 new articles
DRY_RUN = False                          # True: run on artificial news with planted traps, without Google
BUDGET_GB = 900                          # stop if this month's use, with what is still to be collected, would exceed this
DATA = '/content/drive/MyDrive/india-ml-vs-factors-data'
NB_VERSION = '2026-12-24a'               # must match textsignal.NOTEBOOK_VERSIONS['lesson1b']

# %%
import os, sys, subprocess
IN_COLAB = 'google.colab' in sys.modules
if not DRY_RUN and not PROJECT:
    raise RuntimeError('Put your project ID between the quotation marks after PROJECT, then run all cells again.')
if IN_COLAB:
    if not DRY_RUN:
        from google.colab import auth, drive
        drive.mount('/content/drive')
        auth.authenticate_user()
    for repo in ('india-text-signal', 'nn-market-geometry', 'india-ml-vs-factors'):
        path = f'/content/{repo}'
        if not os.path.isdir(path):
            subprocess.run(['git', 'clone', '-q', f'https://github.com/mriganksahi-beep/{repo}.git', path], check=True)
        subprocess.run(['git', '-C', path, 'pull', '-q'], check=True)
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
if textsignal.NOTEBOOK_VERSIONS['lesson1b'] != NB_VERSION:
    raise RuntimeError('This copy of the notebook is out of date. Close it and open the latest from GitHub: '
                       'https://colab.research.google.com/github/mriganksahi-beep/india-text-signal/blob/main/notebooks/lesson1b_gdelt.ipynb')

import gc, html, tempfile
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib.pyplot as plt
from IPython.display import display, HTML
from nmg.universe import load_prices, select_universe
from textsignal import audit, gdelt, names, newsaudit, synthetic_news

COMMIT = subprocess.run(['git', '-C', ROOT, 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True).stdout.strip()
pd.options.display.float_format = '{:.3f}'.format

# %% [markdown]
# ## 1. The stocks, the sessions and the sampled weeks

# %%
if DRY_RUN:
    START, END, TOP_N, TOP = '2015-03-01', '2017-12-29', 30, 15
    synth = synthetic_news.make()
    STORE, OUT = Path(tempfile.mkdtemp()), Path(f'{ROOT}/results/lesson1b_dry_run')
    light, spells, name_list = synth['prices'], synth['spells'], synth['names']
else:
    START, END, TOP_N, TOP = '2015-03-01', '2026-11-30', 200, 100
    STORE, OUT = Path(f'{DATA}/india-text-signal/gdelt'), Path(f'{DATA}/india-text-signal/lesson1b')
    light, spells = load_prices(columns=['date', 'stock_id', 'turnover_inr'])
    name_list = names.load_names(f'{ROOT}/reference/company_names.csv')
OUT.mkdir(parents=True, exist_ok=True)
assert light['date'].max() >= pd.Timestamp(END), 'the price data end before the period under test'
picks, liq = select_universe(light, spells, END, TOP_N)
universe = audit.universe_days(picks, liq, START, END)
sessions = pd.DatetimeIndex(sorted(light.loc[light['date'].between(START, END), 'date'].unique()))
del light, liq; gc.collect()
weeks = newsaudit.choose_weeks(sessions)
ever = set(universe['stock_id'])
print(f'{len(sessions):,} sessions; {len(ever)} stocks are ever in the top {TOP_N}; {len(weeks)} sampled weeks')
unnamed = sorted(ever - set(name_list['stock_id'].dropna()) - set(names.SAME_COMPANY))
print('stocks without any name:', unnamed or 'none')

# %% [markdown]
# ## 2. The names, for your approval
#
# An article is tied to a stock by these names. **anywhere** means the name counts wherever it appears; **local** means only
# on a listed Indian website; **weak** means it is an ordinary word or shared with another firm, so it also needs a business
# word such as *shares* or *Ltd* beside it. Dates show when a name moved from one stock to another. Plain full company names
# are not shown. Below the names are the phrases that are recognised so as **not** to be mistaken for one of our stocks.
#
# Look for a name that would catch the wrong company, or a common short name that is missing. If anything is wrong, tell me
# before approving. If all is well, copy the code printed below the table into `NAMES_APPROVED` and run all cells again.

# %%
NAMES_CODE = audit.sample_hash([f'method {names.MATCHER_VERSION}'] + [f'{r.stock_id}|{r.match}|{r.rule}|{r[6]}|{r[7]}' for r in name_list.itertuples()])
short = name_list[name_list['stock_id'].isin(ever) & ((name_list['source'] != 'full name') | (name_list['rule'] != 'anywhere'))]
dated = [(f', from {a}' if isinstance(a, str) and a else '') + (f', until {b}' if isinstance(b, str) and b else '') for a, b in zip(short['from'], short['until'])]
shown = short.assign(name=short['name'] + ' [' + short['rule'] + dated + ']').groupby('stock_id')['name'].agg('; '.join)
display(HTML('<div style="columns:2;font-size:12px">' + '<br>'.join(f'<b>{html.escape(i)}</b>: {html.escape(n)}' for i, n in shown.items()) + '</div>'))
display(HTML('<p style="font-size:12px"><b>Not our stocks:</b> ' + html.escape('; '.join(name_list.loc[name_list['rule'] == 'not', 'name'])) + '</p>'))
print('code of this list:', NAMES_CODE)
if not DRY_RUN and NAMES_APPROVED != NAMES_CODE:
    raise RuntimeError(f"Read the list above. If you approve it, set NAMES_APPROVED = '{NAMES_CODE}' in the settings and run all cells again.")

# %% [markdown]
# ## 3. Collect the news
#
# Every query is priced first, which is free. Weeks already on Drive are not collected again.

# %%
week_path = lambda w: STORE / f'week_{w.monday:%Y%m%d}.parquet'
count_path = STORE / 'counts.parquet'
if DRY_RUN:
    counts = synthetic_news.counts(synth, sessions)
    get_week = lambda w: synthetic_news.week(synth, w)[0]
else:
    from google.cloud import bigquery
    client = bigquery.Client(project=PROJECT)
    span = (f"{sessions[0] - pd.Timedelta(days=2):%Y-%m-%d}", f"{sessions[-1] + pd.Timedelta(days=1):%Y-%m-%d}")
    todo = [w for w in weeks.itertuples() if not week_path(w).exists()]
    LEDGER, WEEK_CAP = STORE / 'ledger.csv', 20
    prices = [gdelt.price(client, gdelt.week_sql(w.monday)) for w in todo]
    need = sum(prices) + (0 if count_path.exists() else gdelt.price(client, gdelt.continuity_sql(*span)))
    used = newsaudit.spent(LEDGER)
    print(f'{len(todo)} weeks still to collect; everything together would scan {need:.0f} GB; {used:.0f} GB used earlier this month')
    if max(prices, default=0) > WEEK_CAP or need + used > BUDGET_GB:
        raise RuntimeError(f'A week costs more than {WEEK_CAP} GB, or the total is above the budget of {BUDGET_GB} GB. Nothing was collected.')
    counts = newsaudit.fetch(count_path, lambda: newsaudit.query_frame(client, gdelt.continuity_sql(*span), 80, ['day', 'site', 'articles'], LEDGER), gdelt.continuity_sql(*span))
    get_week = lambda w: newsaudit.query_frame(client, gdelt.week_sql(w.monday), WEEK_CAP, newsaudit.WEEK_COLUMNS, LEDGER)

parts, collected = [], []
for w in weeks.itertuples():
    articles = newsaudit.fetch(week_path(w), lambda: get_week(w), gdelt.week_sql(w.monday))
    collected.append({'monday': w.monday, 'articles': articles['url'].nunique(), 'from listed websites': int(articles.drop_duplicates('url')['listed'].sum())})
    parts.append(newsaudit.attribute(articles, name_list, w, newsaudit.members(universe, w)))
    print(f"{w.monday.date()}: {collected[-1]['articles']:,} articles, {parts[-1]['url'].nunique():,} attributed to our stocks", flush=True)
found = pd.concat([p for p in parts if len(p)], ignore_index=True)
collected = pd.DataFrame(collected)
del parts, articles; gc.collect()

# %% [markdown]
# ## 4. The rules

# %%
earlier = [pd.read_parquet(STORE / f'check_{k}.parquet')['url'] for k in range(1, ATTEMPT) if not DRY_RUN]      # articles checked before a repair
check = newsaudit.draw_check(found, ATTEMPT, pd.concat(earlier) if earlier else ())
CODE = newsaudit.check_code(check)
assert len(check) == newsaudit.N_CHECK, f'only {len(check)} articles could be drawn'
done = bool(CHECKED) and CHECKED == CODE
if CHECKED and not done:
    print(f'WARNING: your answers belong to another sample (code {CHECKED}) and are ignored. The articles in section 6 have the code {CODE}.')
if done:
    if WRONG is None:
        raise RuntimeError('CHECKED is set but WRONG is not. Enter the numbers of the wrong articles, or [] if there are none.')
    assert set(WRONG) | set(PRICE_ONLY) <= set(check['id']), 'a number is not in the list'
    check[['id', 'url', 'stock_id', 'how']].assign(wrong=check['id'].isin(WRONG)).to_parquet(STORE / f'check_{ATTEMPT}.parquet', index=False)
cont = newsaudit.continuity(counts, sessions)
cover = newsaudit.coverage(found, weeks, universe, (TOP, TOP_N))
read = newsaudit.readable(found)
v = newsaudit.verdict(cont, cover, read, len(set(WRONG)) if done else None, top=TOP)
display(v)
print(newsaudit.decision(v))
by_how = check.assign(wrong=check['id'].isin(WRONG or [])).groupby('how')['wrong'].agg(['size', 'sum']).rename(columns={'size': 'checked', 'sum': 'wrong'}) if done else None
if done:
    print('errors by where the name was found:'); display(by_how)

# %% [markdown]
# ## 5. Description, without a verdict

# %%
yearly = cover.drop(columns='monday').groupby('year').mean()
yearly['normal supply'] = cont.groupby(cont['session'].dt.year)['enough'].mean()
yearly['words to read'] = read
yearly['only mentioned'] = (found['how'] == 'mention').groupby(found['monday'].dt.year).mean()
titles = found.drop_duplicates('url').query("title != ''")
yearly['repeated titles'] = titles.assign(t=titles['title'].map(names.title_words)).drop_duplicates(['monday', 't', 'site']).duplicated(['monday', 't']).groupby(titles['monday'].dt.year).mean()
display(yearly)

c = counts.assign(year=pd.to_datetime(counts['day']).dt.year)
sites = c.pivot_table(index='site', columns='year', values='articles', aggfunc='sum', fill_value=0)
sites = (sites / sites.sum()).loc[sites.sum(axis=1).sort_values(ascending=False).index]
print('share of the listed websites in each year')
display(sites)

fig, ax = plt.subplots(1, 2, figsize=(12, 4))
for col, label, colour in [(f'top {TOP}', f'{TOP} most traded', '#1f4e79'), (f'top {TOP_N}', f'{TOP_N} most traded', '#5b9bd5'),
                           (f'top {TOP}, in title or link', f'{TOP} most traded, named in the title or link', '#c55a11')]:
    ax[0].plot(yearly.index, yearly[col], marker='o', color=colour, label=label)
ax[0].axhline(newsaudit.RULES['G2'], color='grey', ls='--', lw=1, label=f'needed for the {TOP} most traded, from 2016')
ax[0].set(ylim=(0, 1.02), ylabel='share of stocks', title='Stocks with news in a sampled week'); ax[0].legend(frameon=False, fontsize=8)
ax[1].plot(cont['session'], cont['articles'], color='#5b9bd5', lw=0.4, label='each session')
ax[1].plot(cont['session'], cont['usual'], color='#1f4e79', lw=1.2, label='usual number')
ax[1].set(ylabel='articles', title='Articles from the listed Indian websites'); ax[1].set_ylim(0); ax[1].legend(frameon=False, fontsize=8)
fig.tight_layout(); fig.savefig(OUT / 'coverage.png', dpi=150); plt.show()

gaps = cont.loc[~cont['enough'], ['session', 'articles', 'usual']]
print(f'{len(gaps)} of {len(cont):,} sessions fall below a quarter of the usual supply')
display(gaps.head(60).reset_index(drop=True))
last = weeks.iloc[-1]
silent = newsaudit.members(universe, last)
silent = silent[(silent['sel_rank'] <= TOP) & ~silent['stock_id'].isin(found.loc[found['monday'] == last['monday'], 'stock_id'])]
print(f"top {TOP} stocks without news in the week of {last['monday'].date()}:", ', '.join(silent['stock_id']) or 'none')

# %% [markdown]
# ## 6. The hand check
#
# Below are 200 attributed articles, drawn at random in equal numbers from each year. For each, decide whether the article is
# about the company named in bold.
#
# - **Right:** the article reports something about the listed company, its subsidiaries or its products. This includes an entry in
#   a list of stocks in the news, a broker's recommendation, a comparison of rates or prices that includes it, an accident, a
#   lawsuit, and a mere move in its share price.
# - **Wrong:** it is about another firm, a foreign parent, a namesake, a fund or a foundation. Or the company is only a person's
#   present or former employer, a sponsor, a place, the giver of an opinion, or one name in a market research report. Or the page
#   is an examination notice, a court document or a message board.
# - **If you cannot decide, count it as wrong.**
#
# Judge all 200 yourself before asking for anyone else's opinion.
#
# The title or the words of the link are usually enough. Where they are not, open the link; if it no longer works, judge by
# what is shown. Enter the numbers of the wrong ones in `WRONG`. Enter in `PRICE_ONLY` those that only report a move in the
# share price; they are not wrong, but they tell us what the chart already shows. Then set `CHECKED` to the code below and
# run all cells again.

# %%
full = name_list[name_list['source'].isin(['full name', 'planted'])].drop_duplicates('stock_id').set_index('stock_id')['name']
def card(r):
    e = lambda s: html.escape(str(s))
    link = f"<a href='{e(r.url)}' target='_blank' rel='noreferrer'>link</a>" if str(r.url).startswith(('http://', 'https://')) else ''
    words = names.has_title(r.title) and html.unescape(r.title) or names.link_words(r.url) or '(no readable words)'
    where = 'named in the title or link' if r.how == 'title' else 'named among the organisations: ' + ', '.join(dict.fromkeys(r.organisations.split(';')))[:200]
    return (f"<div style='margin:10px 0;font-size:13px'><b>{r.id}. {e(full.get(r.stock_id, r.stock_id))} ({e(r.stock_id)})</b> · {r.day} · {e(r.site)} · {link}<br>"
            f"{e(words)}<br><span style='color:#888'>{e(where)}</span></div>")

print('code of this sample:', CODE)
display(HTML(''.join(card(r) for r in check.itertuples())))

# %% [markdown]
# ## 7. Save the results
#
# Only counts and shares are written. No title and no link is saved outside Drive.

# %%
price_line = f"Of the 200 checked articles, {len(set(PRICE_ONLY))} only report a move in the share price." if done else 'The hand check is still to be done.'
report = f"""# Lesson 1b results ({'artificial news' if DRY_RUN else 'GDELT'})

Commit `{COMMIT}`, names `{NAMES_CODE}`, sample `{CODE}` (attempt {ATTEMPT}), run {pd.Timestamp.now():%Y-%m-%d %H:%M}. No return was used.

## Verdict

{v.to_markdown(index=False, floatfmt='.3f')}

**{newsaudit.decision(v)}**

{price_line}

{by_how.to_markdown() if done else ''}

## By year

{yearly.to_markdown(floatfmt='.3f')}

## Share of each listed website, by year

{sites.to_markdown(floatfmt='.3f')}

## Sampled weeks

{collected.assign(monday=collected['monday'].dt.strftime('%Y-%m-%d')).merge(cover.assign(monday=cover['monday'].dt.strftime('%Y-%m-%d')).drop(columns='year'), on='monday').to_markdown(index=False, floatfmt='.3f')}

## Sessions below a quarter of the usual supply

{gaps.assign(session=gaps['session'].dt.strftime('%Y-%m-%d')).to_markdown(index=False, floatfmt='.0f') if len(gaps) else 'None.'}
"""
(OUT / 'RESULTS.md').write_text(report)
print('saved to', OUT)
print(newsaudit.decision(v))
