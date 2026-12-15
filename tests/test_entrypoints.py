"""The ingestion, export and monitor entry points, with sources and the database replaced."""

import subprocess
from datetime import date

import pandas as pd
import pytest
from conftest import bitcoin_batch
from sqlalchemy import create_engine

import export_snapshot
import monitor
from analytics_models import bitcoin_ingestion, macro_ingestion
from analytics_models.sources import SourceError


def bcb_frame(name):
    return pd.DataFrame({"date": [date(2024, 1, 1), date(2024, 2, 1)], "indicator_name": name,
                         "value": [0.4, 0.5]})


def test_macro_collect_keeps_the_sources_that_answered(monkeypatch):
    def fetch(session, code, name, start, end):
        if code == 24369:
            raise SourceError("BCB 24369 timed out")
        return bcb_frame(name)

    monkeypatch.setattr(macro_ingestion, "fetch_bcb", fetch)
    monkeypatch.setattr(macro_ingestion, "download_yfinance", lambda *a, **k: "raw")
    monkeypatch.setattr(macro_ingestion, "parse_yfinance_series", lambda raw, name: bcb_frame(name))
    batch, failed = macro_ingestion.collect(None, date(2024, 3, 1))
    assert failed == ["Unemployment Rate (%)"]
    assert set(batch["indicator_name"]) == {"IPCA - Monthly (%)", macro_ingestion.USD_BRL}


def test_macro_collect_fails_when_no_source_answers(monkeypatch):
    def fail(*args, **kwargs):
        raise SourceError("down")

    monkeypatch.setattr(macro_ingestion, "fetch_bcb", fail)
    monkeypatch.setattr(macro_ingestion, "download_yfinance", fail)
    with pytest.raises(SourceError, match="no macroeconomic source answered"):
        macro_ingestion.collect(None, date(2024, 3, 1))


def test_macro_ingest_replaces_only_the_indicators_in_the_batch(monkeypatch):
    batch = bcb_frame("IPCA - Monthly (%)")
    calls = {}
    monkeypatch.setattr(macro_ingestion, "collect", lambda session, end: (batch, ["USD/BRL"]))
    monkeypatch.setattr(macro_ingestion, "engine_from_env", lambda: "engine")
    monkeypatch.setattr(macro_ingestion, "check_indicators", lambda df: "report")

    def replace(engine, table, df, report, partition_by=None):
        calls.update(engine=engine, table=table, rows=len(df), partition_by=partition_by)
        return len(df)

    monkeypatch.setattr(macro_ingestion, "replace_table", replace)
    assert macro_ingestion.ingest_macro_data() == 2
    assert calls == {"engine": "engine", "table": "gold_economic_indicators", "rows": 2,
                     "partition_by": "indicator_name"}


def test_bitcoin_ingest_writes_the_parsed_history(monkeypatch):
    batch = bitcoin_batch(10)
    monkeypatch.setattr(bitcoin_ingestion, "download_yfinance", lambda ticker, start: ticker)
    monkeypatch.setattr(bitcoin_ingestion, "parse_bitcoin", lambda raw: batch)
    monkeypatch.setattr(bitcoin_ingestion, "engine_from_env", lambda: "engine")
    monkeypatch.setattr(bitcoin_ingestion, "check_bitcoin", lambda df: "report")
    seen = {}

    def replace(engine, table, df, report):
        seen.update(table=table, rows=len(df))
        return len(df)

    monkeypatch.setattr(bitcoin_ingestion, "replace_table", replace)
    assert bitcoin_ingestion.ingest_bitcoin_data() == 10
    assert seen == {"table": "gold_bitcoin_metrics", "rows": 10}


@pytest.fixture
def sqlite_gold(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'gold.db'}")
    bitcoin_batch(3).to_sql("gold_bitcoin_metrics", engine, index=False)
    bcb_frame("IPCA - Monthly (%)").to_sql("gold_economic_indicators", engine, index=False)
    yield engine
    engine.dispose()


def test_export_writes_one_parquet_per_gold_table(monkeypatch, tmp_path, sqlite_gold):
    monkeypatch.setattr(export_snapshot, "engine_from_env", lambda: sqlite_gold)
    counts = export_snapshot.export(tmp_path / "snap")
    assert counts == {"gold_bitcoin_metrics": 3, "gold_economic_indicators": 2}
    assert len(pd.read_parquet(tmp_path / "snap" / "gold_bitcoin_metrics.parquet")) == 3


def test_monitor_reports_a_responding_database(monkeypatch, sqlite_gold):
    monkeypatch.setattr(monitor, "engine_from_env", lambda: sqlite_gold)
    docker = subprocess.CompletedProcess([], 0, stdout="db - Up", stderr="")
    monkeypatch.setattr(monitor.subprocess, "run", lambda *a, **k: docker)
    assert monitor.check_infrastructure() is True


def test_monitor_fails_when_the_database_does_not_answer(monkeypatch, tmp_path):
    empty = create_engine(f"sqlite:///{tmp_path / 'empty.db'}")
    monkeypatch.setattr(monitor, "engine_from_env", lambda: empty)
    docker = subprocess.CompletedProcess([], 1, stdout="", stderr="no docker")
    monkeypatch.setattr(monitor.subprocess, "run", lambda *a, **k: docker)
    assert monitor.check_infrastructure() is False
    empty.dispose()
