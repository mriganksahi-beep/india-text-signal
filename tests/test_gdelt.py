"""Checks on the BigQuery helpers, with a stand-in for BigQuery."""
import re

import pytest

from textsignal import gdelt

pytest.importorskip("google.cloud.bigquery")


class Client:
    def __init__(self, scanned):
        self.scanned, self.ran = scanned, []

    def query(self, sql, job_config):
        self.total_bytes_processed = self.scanned
        if not job_config.dry_run:
            self.ran.append((sql, job_config.maximum_bytes_billed))
        return self

    def result(self):
        return [{"site": "livemint.com", "articles": 3}]


def test_nothing_runs_above_the_cap():
    c = Client(30e9)
    with pytest.raises(RuntimeError, match="not run"):
        gdelt.run(c, "SELECT 1", 25)
    assert not c.ran


def test_a_query_that_runs_carries_a_cap():
    c = Client(5e9)
    assert gdelt.run(c, "SELECT 1", 25) == [{"site": "livemint.com", "articles": 3}]
    assert c.ran[0][1] < 30e9


def test_pricing_reads_nothing():
    c = Client(2e9)
    assert set(gdelt.column_costs(c, "2020-01-01")) == set(gdelt.COLUMNS) and not c.ran


def test_every_query_names_its_days():
    sql = gdelt.site_counts_sql("2016-03-09", "2016-03-09")
    assert sql.count("_PARTITIONTIME") == 2 and "livemint.com" in sql
    words = re.compile(re.search(r"DocumentIdentifier, r'(.+?)'\)", sql)[1])
    assert words.search("https://x.com/companies/alpha-steel-wins-large-order-123.html")
    assert not words.search("https://x.com/articleshow/51234567.cms")


def test_spending_is_recorded(tmp_path):
    from textsignal import newsaudit
    book = tmp_path / "ledger.csv"
    for _ in range(2):
        newsaudit.query_frame(Client(5e9), "SELECT 1", 25, ["site", "articles"], book)
    with pytest.raises(RuntimeError):
        newsaudit.query_frame(Client(30e9), "SELECT 1", 25, ["site"], book)
    assert abs(newsaudit.spent(book) - 10) < 1e-6
