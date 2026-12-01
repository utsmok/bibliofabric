"""Unit tests for hal review fixes."""

import pytest

from bibliofabric import ConfigurationError
from bibliofabric.hal import DocumentFilters
from bibliofabric.hal._async.doctypes import parse_doctypes
from bibliofabric.hal._async.documents import document_query
from bibliofabric.hal.filters import serialize_document_filters


def test_document_query_doi_url():
    assert (
        document_query("https://doi.org/10.1234/example") == 'doiId_s:"10.1234/example"'
    )


def test_bool_filters_lowercase():
    dumped = serialize_document_filters(
        DocumentFilters(open_access=True, in_press=False)
    )
    assert "openAccess_bool:true" in dumped["fq"]
    assert "inPress_bool:false" in dumped["fq"]


def test_parse_doctypes_empty_and_null_arr():
    body = {
        "response": {
            "result": {
                "doc": [
                    {"str": [], "arr": None},
                    {"str": ["ART", "Article"], "arr": {"doc": None}},
                ]
            }
        }
    }
    parsed = parse_doctypes(body)
    assert len(parsed) == 2
    assert parsed[0].code == ""
    assert parsed[1].code == "ART"
    assert parsed[1].children == []


async def test_in_portal_and_collection_validation(client):
    with pytest.raises(ConfigurationError):
        client.in_portal("   ")
    with pytest.raises(ConfigurationError):
        client.in_collection("")
    assert client.in_portal("a/b").path == "search/a%2Fb"
    assert client.in_collection("A/B").path == "search/A%2FB"
