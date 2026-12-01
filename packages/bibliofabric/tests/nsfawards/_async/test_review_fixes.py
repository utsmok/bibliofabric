"""Regression tests for nsfawards review fixes."""

import zipfile

import pytest

from bibliofabric import ConfigurationError, ValidationError
from bibliofabric.nsfawards import (
    NsfAwardsClient,
    NsfAwardsSettings,
    iter_export_awards,
)


def _client() -> NsfAwardsClient:
    return NsfAwardsClient(
        settings=NsfAwardsSettings(_env_file=None, max_requests_per_second=None)
    )


async def test_lookup_get_list_wraps_pydantic_error(httpx_mock) -> None:
    httpx_mock.add_response(json="not-a-list")
    async with _client() as client:
        with pytest.raises(ValidationError) as exc_info:
            await client.lookups.principal_investigators("Smith")
        assert exc_info.value.response is not None
        assert exc_info.value.request is not None


async def test_lookup_rejects_blank_and_encodes_segments(httpx_mock) -> None:
    httpx_mock.add_response(json=[])
    async with _client() as client:
        with pytest.raises(ConfigurationError):
            await client.lookups.congressional_districts("   ")
        with pytest.raises(ConfigurationError):
            await client.lookups.principal_investigators("  ")
        await client.lookups.principal_investigators("A/B?C")
    request = httpx_mock.get_requests()[0]
    assert "v2/piLookup/A%2FB%3FC/300" in str(request.url)


async def test_project_outcomes_encodes_id(httpx_mock) -> None:
    httpx_mock.add_response(json={"response": {"award": [{"id": "123"}]}})
    async with _client() as client:
        award = await client.awards.project_outcomes("12/34")
    assert award.id == "123"
    assert "v1/awards/12%2F34/projectoutcomes.json" in str(
        httpx_mock.get_requests()[0].url
    )


def test_iter_export_awards_skips_dirs_and_non_json(tmp_path) -> None:
    archive = tmp_path / "export.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr("subdir/", "")
        zf.writestr("README.txt", "not json")
        zf.writestr("subdir/award.json", '{"awd_id": "2000001"}')
    records = list(iter_export_awards(archive))
    assert len(records) == 1
    assert records[0].awd_id == "2000001"
