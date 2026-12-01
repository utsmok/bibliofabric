"""Unit tests for dryad review fixes."""

import pytest

from bibliofabric import ConfigurationError
from bibliofabric.dryad import DryadSearchFilters, DryadVersionFields


def test_dryad_aliases():
    version = DryadVersionFields.model_validate(
        {"relatedWorks": [{"relationship": "article", "identifier": "10.1234/x"}]}
    )
    assert len(version.related_works) == 1
    dumped = DryadSearchFilters(
        related_work_identifier="10.1234/x",
        related_work_relationship="article",
    ).model_dump(exclude_none=True, by_alias=True)
    assert dumped == {
        "relatedWorkIdentifier": "10.1234/x",
        "relatedWorkRelationship": "article",
    }


async def test_versions_and_files_unsupported_ops(client):
    for res in (client.versions, client.files):
        with pytest.raises(ConfigurationError):
            await res.search()
        with pytest.raises(ConfigurationError):
            await res.collect()
        with pytest.raises(ConfigurationError):
            await res.first()
        with pytest.raises(ConfigurationError):
            await res.count()


async def test_reports_null_links(client, httpx_mock):
    httpx_mock.add_response(json={"_links": None})
    assert await client.reports.names() == []
