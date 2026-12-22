"""GDELT's record of world news, read through Google BigQuery.

BigQuery counts the columns and days a query scans, and the first 1 TiB each month is free. Every query here therefore
names its days, is priced before it runs, and carries a cap above which BigQuery refuses to run it.
"""
from __future__ import annotations

TABLE = "gdelt-bq.gdeltv2.gkg_partitioned"
GB = 1e9

# Indian news websites, as GDELT names them. Fixed on 22 December 2026, before any GDELT data had been seen.
SITES = ["indiatimes.com", "moneycontrol.com", "livemint.com", "business-standard.com", "thehindubusinessline.com",
         "financialexpress.com", "ndtv.com", "thehindu.com", "indianexpress.com", "hindustantimes.com", "businesstoday.in",
         "zeebiz.com", "cnbctv18.com", "bloombergquint.com", "ndtvprofit.com", "deccanherald.com", "news18.com",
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
