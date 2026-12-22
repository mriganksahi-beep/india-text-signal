# %% [markdown]
# # Lesson 1b, setup check: can we reach GDELT, and what would it cost?
#
# *india-text-signal · about five minutes · no company and no return is looked at*
#
# This notebook does two things. It asks Google BigQuery how much data our queries would scan, which is free, and it
# counts the articles from a fixed list of Indian news websites on two single days. The answers fix the technical design
# of Lesson 1b. The rules of that lesson are already written in `docs/PLAN.md` and do not depend on what is seen here.
#
# **Before you start,** create a Google Cloud project with the free BigQuery sandbox and put its ID in the cell below.
# No payment card is needed. If Google asks you to turn on billing, decline.

# %%
# ---- settings ----
PROJECT = ''                             # your Google Cloud project ID, e.g. 'india-text-signal-123456'
CAP_GB = 25                              # no single query may scan more than this; the free allowance is about 1,000 a month
DATA = '/content/drive/MyDrive/india-ml-vs-factors-data'

# %%
import json, os, subprocess, sys
from pathlib import Path
if not PROJECT:
    raise RuntimeError("Put your project ID between the quotation marks after PROJECT in the cell above, then run all cells again.")
from google.colab import auth, drive
drive.mount('/content/drive')
auth.authenticate_user()
path = '/content/india-text-signal'
if not os.path.isdir(path):
    subprocess.run(['git', 'clone', '-q', 'https://github.com/mriganksahi-beep/india-text-signal.git', path], check=True)
subprocess.run(['git', '-C', path, 'pull', '-q'], check=True)
for m in [m for m in sys.modules if m.split('.')[0] == 'textsignal']:
    del sys.modules[m]
sys.path.insert(0, f'{path}/src')

import pandas as pd
from google.cloud import bigquery
from textsignal import gdelt
client = bigquery.Client(project=PROJECT)

# %% [markdown]
# ## 1. What would each part cost? (free)

# %%
found = {'days': {}, 'counts': {}, 'errors': []}
for day in ('2016-03-09', '2020-03-11', '2025-03-12'):
    found['days'][day] = gdelt.column_costs(client, day)
display(pd.DataFrame(found['days']).round(2).rename_axis('GB for one day'))

whole = f"SELECT DATE, SourceCommonName FROM `{gdelt.TABLE}` WHERE {gdelt.days('2015-03-01', '2026-11-30')}"
found['continuity_gb'] = gdelt.price(client, whole)
print(f"counting articles by website over the whole period: {found['continuity_gb']:.0f} GB")

# %% [markdown]
# ## 2. How many articles, on two single days?

# %%
for day in ('2016-03-09', '2025-03-12'):
    try:
        found['counts'][day] = gdelt.run(client, gdelt.site_counts_sql(day, day), CAP_GB)
        display(pd.DataFrame(found['counts'][day]).style.set_caption(day))
    except RuntimeError as e:
        found['errors'].append(f'{day}: {e}')
        print(day, e)

# %% [markdown]
# ## 3. Save the answers to Drive

# %%
OUT = Path(f'{DATA}/india-text-signal/lesson1b')
OUT.mkdir(parents=True, exist_ok=True)
(OUT / 'setup.json').write_text(json.dumps(found, indent=1, default=str))
print('Finished. Saved to', OUT / 'setup.json')
