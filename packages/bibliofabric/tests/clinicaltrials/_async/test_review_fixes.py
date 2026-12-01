"""Unit tests for clinicaltrials review fixes."""

import pytest

from bibliofabric import ConfigurationError
from bibliofabric.clinicaltrials import FieldValuesStats


def test_field_values_stats_accepts_string_min_max():
    stats = FieldValuesStats.model_validate(
        {"field": "StartDate", "min": "1999-01-01", "max": "2026-12-31"}
    )
    assert stats.min == "1999-01-01"
    assert stats.max == "2026-12-31"


async def test_normalize_id_tight_pattern_and_trailing_slash(client):
    assert (
        client.studies._normalize_id("https://clinicaltrials.gov/study/NCT00841061/")
        == "NCT00841061"
    )
    with pytest.raises(ConfigurationError):
        client.studies._normalize_id("NCT123")
    with pytest.raises(ConfigurationError):
        client.studies._normalize_id("NCT00000000")


async def test_download_csv_creates_parent_and_sets_accept(
    client, httpx_mock, tmp_path
):
    httpx_mock.add_response(text="NCT Number\nNCT00841061\n")
    dest = tmp_path / "nested" / "dir" / "studies.csv"
    result = await client.studies.download_csv(dest, query="cancer")
    assert result == dest
    assert dest.exists()
    assert httpx_mock.get_request().headers["accept"] == "text/csv"
