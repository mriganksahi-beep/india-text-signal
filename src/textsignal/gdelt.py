"""GDELT's record of world news, read through Google BigQuery.

BigQuery counts the columns and days a query scans, and the first 1 TiB each month is free. Every query here therefore
names its days, is priced before it runs, and carries a cap above which BigQuery refuses to run it.
"""
from __future__ import annotations

TABLE = "gdelt-bq.gdeltv2.gkg_partitioned"
GB = 1e9

# Indian news websites, as GDELT names them. Fixed on 22 December 2026. bqprime.com, a later name of bloombergquint.com, was
# added after the setup check and before the lesson was run.
SITES = ["indiatimes.com", "moneycontrol.com", "livemint.com", "business-standard.com", "thehindubusinessline.com",
         "financialexpress.com", "ndtv.com", "thehindu.com", "indianexpress.com", "hindustantimes.com", "businesstoday.in",
         "zeebiz.com", "cnbctv18.com", "bloombergquint.com", "bqprime.com", "ndtvprofit.com", "deccanherald.com", "news18.com",
         "firstpost.com", "indiainfoline.com", "equitybulls.com"]

COLUMNS = ["DATE", "SourceCommonName", "DocumentIdentifier", "V2Organizations", "V2Themes", "V2Locations", "V2Tone", "Extras"]


def days(start: str, end: str) -> str:
    """The condition that limits a query to whole days, both included (UTC). Fixed dates let BigQuery skip the rest."""
    return f"_PARTITIONTIME >= TIMESTAMP('{start}') AND _PARTITIONTIME < TIMESTAMP_ADD(TIMESTAMP('{end}'), INTERVAL 1 DAY)"


def price(client, sql: str) -> float:
    """What a query would scan, in GB. A dry run: nothing is read and nothing is charged."""
    from google.cloud import bigquery
    job = client.query(sql, job_config=bigquery.QueryJobConfig(dry_run=True, use_query_cache=False))
    return job.total_bytes_processed / GB


def run(client, sql: str, cap_gb: float) -> list[dict]:
    """Run a query unless it would scan more than ``cap_gb``."""
    from google.cloud import bigquery
    need = price(client, sql)
    if need > cap_gb:
        raise RuntimeError(f"this query would scan {need:.1f} GB, above the cap of {cap_gb} GB; it was not run")
    job = client.query(sql, job_config=bigquery.QueryJobConfig(maximum_bytes_billed=int(cap_gb * 1.1 * GB)))
    return [dict(r.items()) for r in job.result()]


def column_costs(client, day: str) -> dict[str, float]:
    """GB scanned by each column for one day."""
    return {c: price(client, f"SELECT {c} FROM `{TABLE}` WHERE {days(day, day)}") for c in COLUMNS}


def site_counts_sql(start: str, end: str) -> str:
    """Articles per listed website, with how many carry a title and how many have a link of at least four words."""
    sites = ", ".join(f"'{s}'" for s in SITES)
    return f"""
SELECT SourceCommonName AS site, COUNT(*) AS articles,
       COUNTIF(REGEXP_CONTAINS(Extras, r'<PAGE_TITLE>.+?</PAGE_TITLE>')) AS with_title,
       COUNTIF(REGEXP_CONTAINS(DocumentIdentifier, r'[A-Za-z]+[-_][A-Za-z0-9]+[-_][A-Za-z0-9]+[-_][A-Za-z0-9]+')) AS with_words
FROM `{TABLE}`
WHERE {days(start, end)} AND SourceCommonName IN ({sites})
GROUP BY site ORDER BY articles DESC"""


# An article's day in Indian time, with the day ending at 8 pm: UTC + 5:30 for India + 4:00 so that 8 pm becomes midnight.
NEWS_DAY = "DATE(TIMESTAMP_ADD(SAFE.PARSE_TIMESTAMP('%Y%m%d%H%M%S', CAST(DATE AS STRING)), INTERVAL 570 MINUTE))"


def _sites() -> str:
    return ", ".join(f"'{s}'" for s in SITES)


def continuity_sql(start: str, end: str) -> str:
    """Articles per day and listed website over the whole period."""
    return f"""
SELECT {NEWS_DAY} AS day, SourceCommonName AS site, COUNT(*) AS articles
FROM `{TABLE}`
WHERE {days(start, end)} AND SourceCommonName IN ({_sites()})
GROUP BY day, site"""


def week_sql(monday) -> str:
    """Every article of one news week, Friday 8 pm to Friday 8 pm in Indian time, that comes from a listed website or
    mentions a place in India."""
    import pandas as pd
    monday = pd.Timestamp(monday)
    day = lambda n: f"{monday + pd.Timedelta(days=n):%Y-%m-%d}"
    return f"""
SELECT {NEWS_DAY} AS day, SourceCommonName AS site, DocumentIdentifier AS url,
       REGEXP_EXTRACT(Extras, r'<PAGE_TITLE>(.*?)</PAGE_TITLE>') AS title,
       REGEXP_REPLACE(V2Organizations, r',[0-9]+', '') AS organisations,
       SAFE_CAST(SPLIT(V2Tone, ',')[SAFE_OFFSET(0)] AS FLOAT64) AS tone,
       SourceCommonName IN ({_sites()}) AS listed
FROM `{TABLE}`
WHERE {days(day(-3), day(4))}
  AND {NEWS_DAY} BETWEEN DATE '{day(-2)}' AND DATE '{day(4)}'
  AND (SourceCommonName IN ({_sites()}) OR REGEXP_CONTAINS(V2Locations, r'#IN#'))"""
