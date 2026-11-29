"""Query helpers: clause(), date_range(), and combine()."""

from datetime import date, datetime, timedelta, timezone

import pytest

from bibliofabric import ConfigurationError
from bibliofabric.arxiv import clause, combine, date_range


def test_clause_strips_and_quotes_the_value():
    assert clause("au", "  maldacena ") == "au:maldacena"
    assert clause("ti", "attention is all you need") == (
        'ti:"attention is all you need"'
    )


def test_clause_rejects_an_empty_value_and_double_quotes():
    with pytest.raises(ConfigurationError):
        clause("au", "   ")
    with pytest.raises(ConfigurationError):
        clause("au", 'sa"id')


def test_date_range_formats_gmt_stamps():
    assert (
        date_range(
            "submittedDate",
            datetime(2026, 1, 2, 3, 4),
            datetime(2026, 2, 3, 4, 5),
        )
        == "submittedDate:[202601020304 TO 202602030405]"
    )
    assert (
        date_range("submittedDate", date(2026, 1, 2), date(2026, 2, 3))
        == "submittedDate:[202601020000 TO 202602032359]"
    )


def test_date_range_fills_missing_bounds_with_dates_the_api_accepts():
    assert (
        date_range("submittedDate", start=date(2026, 1, 2))
        == "submittedDate:[202601020000 TO 209912312359]"
    )
    assert (
        date_range("submittedDate", end=date(2026, 2, 3))
        == "submittedDate:[199101010000 TO 202602032359]"
    )
    assert date_range("submittedDate") == "submittedDate:[199101010000 TO 209912312359]"


def test_date_range_converts_datetimes_to_utc():
    moment = datetime(2026, 1, 2, 3, 4, tzinfo=timezone(timedelta(hours=2)))
    assert (
        date_range("submittedDate", moment)
        == "submittedDate:[202601020104 TO 209912312359]"
    )


def test_combine_joins_with_the_operator():
    assert combine("au:einstein", "cat:physics") == "au:einstein AND cat:physics"
    assert combine("au:einstein", "cat:physics", operator="OR") == (
        "au:einstein OR cat:physics"
    )
    assert combine("au:einstein", "cat:physics", operator="ANDNOT") == (
        "au:einstein ANDNOT cat:physics"
    )


def test_combine_needs_clauses_and_a_known_operator():
    with pytest.raises(ConfigurationError):
        combine()
    with pytest.raises(ConfigurationError):
        combine("au:einstein", operator="XOR")


def test_helpers_compose_into_one_query():
    query = combine(
        clause("cat", "cs.CL"),
        date_range("submittedDate", date(2026, 1, 1), date(2026, 6, 30)),
    )
    assert query == "cat:cs.CL AND submittedDate:[202601010000 TO 202606302359]"
