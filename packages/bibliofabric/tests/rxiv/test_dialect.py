"""Unit tests for the bioRxiv path helpers in ``bibliofabric.rxiv.dialect``."""

from datetime import date, datetime

import pytest

from bibliofabric import ConfigurationError
from bibliofabric.rxiv import date_range, server_segment


def test_date_range_accepts_strings_dates_and_datetimes():
    assert date_range("2026-11-01", "2026-11-02") == "2026-11-01/2026-11-02"
    assert date_range(date(2026, 11, 1), date(2026, 11, 2)) == "2026-11-01/2026-11-02"
    assert date_range(datetime(2026, 11, 1, 23, 0), datetime(2026, 11, 2, 5, 0)) == (
        "2026-11-01/2026-11-02"
    )
    assert date_range("2026-11-01", date(2026, 11, 1)) == "2026-11-01/2026-11-01"


def test_date_range_rejects_dates_that_do_not_exist():
    with pytest.raises(ConfigurationError, match="YYYY-MM-DD"):
        date_range("2026-02-31", "2026-11-02")


def test_date_range_rejects_strings_it_cannot_parse():
    with pytest.raises(ConfigurationError, match="YYYY-MM-DD"):
        date_range("2026-11-01\n", "2026-11-02")
    with pytest.raises(ConfigurationError, match="YYYY-MM-DD"):
        date_range(date(2026, 11, 1), "11/02/2026")


def test_date_range_rejects_a_reversed_interval():
    with pytest.raises(ConfigurationError, match="lies after end"):
        date_range("2026-11-03", "2026-11-02")


def test_server_segment_lowercases_known_servers():
    assert server_segment(" bioRxiv ") == "biorxiv"
    assert server_segment("MEDRXIV") == "medrxiv"


def test_server_segment_rejects_unknown_servers():
    with pytest.raises(ConfigurationError, match="server must be one of"):
        server_segment("arxiv")
