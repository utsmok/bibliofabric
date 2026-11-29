"""Typed and text shortcuts over content negotiation."""

import pytest

from bibliofabric import ConfigurationError, NotFoundError
from bibliofabric.doi import (
    BIBTEX,
    CSL_JSON,
    DATACITE_JSON,
    SCHEMAORG_JSONLD,
    CslItem,
    DataciteRecord,
    SchemaOrgThing,
)

from ..conftest import load_fixture

CSL = load_fixture("cn_crossref_csl.json")
DATACITE = load_fixture("cn_datacite_datacite.json")
SCHEMAORG = load_fixture("cn_datacite_schemaorg.json")
BIBTEX_BODY = load_fixture("cn_crossref_bibtex.bib")


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


async def test_csl_returns_a_csl_item(client, httpx_mock):
    httpx_mock.add_response(json=CSL, headers={"content-type": CSL_JSON})
    item = await client.csl("10.1038/nature12373")
    assert isinstance(item, CslItem)
    assert item.title == "Nanometre-scale thermometry in a living cell"
    assert last_request(httpx_mock).headers["accept"] == CSL_JSON


async def test_datacite_returns_a_datacite_record(client, httpx_mock):
    httpx_mock.add_response(json=DATACITE, headers={"content-type": DATACITE_JSON})
    record = await client.datacite("10.5281/zenodo.1238808")
    assert isinstance(record, DataciteRecord)
    assert record.publication_year == 2018


async def test_schema_org_returns_a_schema_org_thing(client, httpx_mock):
    httpx_mock.add_response(json=SCHEMAORG, headers={"content-type": SCHEMAORG_JSONLD})
    thing = await client.schema_org("10.5281/zenodo.1238808")
    assert isinstance(thing, SchemaOrgThing)
    assert thing.type == "SoftwareSourceCode"


async def test_text_returns_a_text_representation(client, httpx_mock):
    httpx_mock.add_response(text=BIBTEX_BODY, headers={"content-type": BIBTEX})
    body = await client.text("10.1038/nature12373", BIBTEX)
    assert body.lstrip().startswith("@article")
    assert last_request(httpx_mock).headers["accept"] == BIBTEX


async def test_text_rejects_a_json_media_type_without_request(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="typed model"):
        await client.text("10.1038/nature12373", CSL_JSON)
    assert not httpx_mock.get_requests()


async def test_a_204_answer_raises_not_found(client, httpx_mock):
    httpx_mock.add_response(status_code=204)
    with pytest.raises(NotFoundError, match="204"):
        await client.csl("10.1038/nature12373")
    httpx_mock.add_response(status_code=204)
    with pytest.raises(NotFoundError, match="204"):
        await client.text("10.1038/nature12373", BIBTEX)
