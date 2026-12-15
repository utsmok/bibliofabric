"""The single-term route, its double-encoded IRI, and its guards."""

import pytest

from bibliofabric import ConfigurationError
from bibliofabric.ols import OlsTerm

from ..conftest import load_fixture

TERM_PATH = (
    "/ols4/api/ontologies/efo/terms/"
    "http%253A%252F%252Fwww.ebi.ac.uk%252Fefo%252FEFO_1001503"
)


async def test_get_encodes_the_iri_twice(client, httpx_mock):
    """The Tomcat front end decodes one level, so the client sends it doubled."""
    httpx_mock.add_response(json=load_fixture("term.json"))
    term = await client.terms.get("efo", "http://www.ebi.ac.uk/efo/EFO_1001503")
    assert isinstance(term, OlsTerm)
    # raw_path keeps the wire encoding: the IRI really went out doubled.
    assert httpx_mock.get_requests()[-1].url.raw_path.decode() == TERM_PATH
    assert term.iri == "http://www.ebi.ac.uk/efo/EFO_1001503"
    assert term.label == "type II diabetes mellitus with acanthosis nigricans"
    assert term.obo_id == "EFO:1001503"
    assert term.short_form == "EFO_1001503"
    assert term.ontology_name == "efo"
    assert "acanthosis nigricans (AN) in type 2 diabetes mellitus (T2DM)" in (
        term.description
    )
    assert "Type 2 diabetes mellitus with acanthosis nigricans" in term.synonyms


async def test_get_encodes_the_ontology_id(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("term.json"))
    await client.terms.get("efo", "http://www.ebi.ac.uk/efo/EFO_1001503")
    path = httpx_mock.get_requests()[-1].url.raw_path.decode()
    assert path.startswith("/ols4/api/ontologies/efo/terms/http%253A%252F%252F")


async def test_get_requires_a_full_iri(client):
    with pytest.raises(ConfigurationError, match="iri must be a full IRI"):
        await client.terms.get("efo", "EFO_1001503")
