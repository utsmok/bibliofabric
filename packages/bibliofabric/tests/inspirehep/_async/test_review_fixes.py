"""Unit tests for inspirehep review fixes."""

import pytest

from bibliofabric import ConfigurationError
from bibliofabric.inspirehep import (
    ExperimentMetadata,
    InstitutionMetadata,
    JournalMetadata,
    LiteratureMetadata,
)


def test_models_accept_wire_shapes():
    inst = InstitutionMetadata.model_validate({"ICN": ["CERN"]})
    assert inst.icn == ["CERN"]
    journal = JournalMetadata.model_validate(
        {"issn": [{"value": "0370-2693", "medium": "print"}, "1873-2445"]}
    )
    assert len(journal.issn) == 2
    exp = ExperimentMetadata.model_validate(
        {"accelerator": {"value": "LHC", "curated": True}}
    )
    assert exp.accelerator == {"value": "LHC", "curated": True}
    lit = LiteratureMetadata.model_validate(
        {
            "report_numbers": [{"value": "CERN-1", "hidden": False}],
            "public_notes": [{"value": "note", "source": "arXiv", "id": 1}],
            "title_translations": [{"title": "T", "language": "fr", "order": 1}],
            "authors": [
                {
                    "full_name": "Doe, J.",
                    "raw_affiliations": [{"value": "CERN", "id": 1}],
                }
            ],
        }
    )
    assert lit.report_numbers[0]["hidden"] is False


async def test_by_doi_keeps_slash_and_rejects_blank(client, httpx_mock):
    httpx_mock.add_response(json={"id": "1", "metadata": {"control_number": 1}})
    await client.literature.by_doi("10.1234/abc")
    assert httpx_mock.get_request().url.path.endswith("/doi/10.1234/abc")
    with pytest.raises(ConfigurationError):
        await client.literature.by_doi("   ")


async def test_by_orcid_rejects_blank_and_quotes(client, httpx_mock):
    with pytest.raises(ConfigurationError):
        await client.authors.by_orcid("  ")
    httpx_mock.add_response(json={"id": "1", "metadata": {"control_number": 1}})
    await client.authors.by_orcid("0000-0001-2345-6789")
    assert httpx_mock.get_request().url.path.endswith("/orcid/0000-0001-2345-6789")


async def test_normalize_id_strips_trailing_slash(client):
    assert (
        client.literature._normalize_id("https://inspirehep.net/api/literature/451647/")
        == "451647"
    )
