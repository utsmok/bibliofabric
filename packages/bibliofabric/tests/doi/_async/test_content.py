"""Content negotiation: Accept headers, typed JSON, text representations."""

import pytest

from bibliofabric import APIError, ConfigurationError, ValidationError
from bibliofabric.doi import (
    BIBTEX,
    CSL_JSON,
    DATACITE_JSON,
    RIS,
    SCHEMAORG_JSONLD,
    UNIXREF_XML,
    CslItem,
    DataciteRecord,
    SchemaOrgThing,
)

from ..conftest import load_fixture

CSL = load_fixture("cn_crossref_csl.json")
DATACITE = load_fixture("cn_datacite_datacite.json")


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


async def test_content_parses_csl_json(client, httpx_mock):
    httpx_mock.add_response(json=CSL, headers={"content-type": CSL_JSON})
    item = await client.content("10.1038/nature12373", CSL_JSON)
    assert isinstance(item, CslItem)
    assert item.DOI == "10.1038/nature12373"
    assert item.title == "Nanometre-scale thermometry in a living cell"
    assert item.container_title == "Nature"
    request = last_request(httpx_mock)
    assert request.url.path == "/10.1038/nature12373"
    assert request.headers["accept"] == CSL_JSON


async def test_content_parses_the_csl_json_of_medra(client, httpx_mock):
    httpx_mock.add_response(
        json=load_fixture("cn_medra_csl.json"), headers={"content-type": CSL_JSON}
    )
    item = await client.content("10.1400/56174", CSL_JSON)
    assert isinstance(item, CslItem)
    assert item.type == "article-journal"
    assert item.container_title == "Ce.S.E.T. - Atti degli incontri"
    assert item.model_extra["ISSN"] == "00000001"


async def test_content_parses_datacite_json(client, httpx_mock):
    httpx_mock.add_response(json=DATACITE, headers={"content-type": DATACITE_JSON})
    record = await client.content("10.5281/zenodo.1238808", DATACITE_JSON)
    assert isinstance(record, DataciteRecord)
    assert record.doi == "10.5281/ZENODO.1238808"
    assert record.publication_year == 2018
    assert record.model_extra["agency"] == "datacite"


async def test_content_parses_schemaorg_jsonld(client, httpx_mock):
    httpx_mock.add_response(
        json=load_fixture("cn_datacite_schemaorg.json"),
        headers={"content-type": SCHEMAORG_JSONLD},
    )
    thing = await client.content("10.5281/zenodo.1238808", SCHEMAORG_JSONLD)
    assert isinstance(thing, SchemaOrgThing)
    assert thing.type == "SoftwareSourceCode"
    assert thing.id == "https://doi.org/10.5281/zenodo.1238808"


async def test_content_parses_a_media_type_with_parameters(client, httpx_mock):
    httpx_mock.add_response(json=CSL, headers={"content-type": CSL_JSON})
    item = await client.content("10.1038/nature12373", f"{CSL_JSON}; charset=utf-8")
    assert isinstance(item, CslItem)
    assert last_request(httpx_mock).headers["accept"] == f"{CSL_JSON}; charset=utf-8"


async def test_content_compares_the_media_type_without_its_parameters(
    client, httpx_mock
):
    """``; q=`` weights on the request and ``; charset=`` on the answer do not count."""
    httpx_mock.add_response(json=CSL, headers={"content-type": CSL_JSON})
    item = await client.content("10.1038/nature12373", f"{CSL_JSON}; q=0.8")
    assert isinstance(item, CslItem)
    bib = load_fixture("cn_crossref_bibtex.bib")
    httpx_mock.add_response(
        text=bib, headers={"content-type": f"{BIBTEX}; charset=utf-8"}
    )
    assert (
        (await client.content("10.1038/nature12373", BIBTEX))
        .strip()
        .startswith("@article")
    )


async def test_content_returns_bibtex_and_ris_as_text(client, httpx_mock):
    bib = load_fixture("cn_crossref_bibtex.bib")
    httpx_mock.add_response(text=bib, headers={"content-type": BIBTEX})
    text = await client.content("10.1038/nature12373", BIBTEX)
    assert isinstance(text, str)
    assert text.strip().startswith("@article")
    ris = load_fixture("cn_crossref_ris.txt")
    httpx_mock.add_response(text=ris, headers={"content-type": RIS})
    assert (await client.content("10.1038/nature12373", RIS)).startswith("TY  - JOUR")
    requests = httpx_mock.get_requests()
    assert requests[0].headers["accept"] == BIBTEX
    assert requests[1].headers["accept"] == RIS


@pytest.mark.parametrize(
    ("fixture", "doi", "media_type", "start"),
    [
        ("cn_medra_bibtex.bib", "10.1400/56174", BIBTEX, "@article"),
        ("cn_datacite_bibtex.bib", "10.5281/zenodo.1238808", BIBTEX, "@misc"),
        ("cn_datacite_ris.txt", "10.5281/zenodo.1238808", RIS, "TY  - COMP"),
        ("cn_crossref_unixref.xml", "10.1038/nature12373", UNIXREF_XML, "<?xml"),
    ],
)
async def test_content_returns_the_text_of_every_agency(
    client, httpx_mock, fixture, doi, media_type, start
):
    body = load_fixture(fixture)
    httpx_mock.add_response(text=body, headers={"content-type": media_type})
    assert (await client.content(doi, media_type)).strip().startswith(start)
    assert last_request(httpx_mock).headers["accept"] == media_type


async def test_content_follows_redirects(client, httpx_mock):
    """The client asks the framework to follow the resolver's 302."""
    httpx_mock.add_response(
        status_code=302,
        headers={"Location": "https://api.crossref.org/v1/works/x/transform"},
        text=load_fixture("redirect_crossref.html"),
    )
    httpx_mock.add_response(json=CSL, headers={"content-type": CSL_JSON})
    item = await client.content("10.1038/nature12373", CSL_JSON)
    assert isinstance(item, CslItem)
    assert len(httpx_mock.get_requests()) == 2


async def test_content_rejects_an_html_answer(client, httpx_mock):
    """A DOI without a metadata server redirects to the publisher's HTML page."""
    httpx_mock.add_response(
        status_code=302,
        headers={"Location": "https://www.nature.com/articles/nature12373"},
        text=load_fixture("redirect_datacite.html"),
    )
    httpx_mock.add_response(
        text="<!DOCTYPE html><html><body>Landing page</body></html>",
        headers={"content-type": "text/html; charset=utf-8"},
    )
    with pytest.raises(APIError, match="answered 'text/html'") as exc_info:
        await client.content("10.1038/nature12373", BIBTEX)
    assert exc_info.value.response is not None
    assert exc_info.value.response.status_code == 200


async def test_content_of_no_metadata_is_none(client, httpx_mock):
    """204 means the DOI exists but the agency has no metadata for it."""
    httpx_mock.add_response(status_code=204)
    httpx_mock.add_response(status_code=204)
    assert await client.content("10.1038/nature12373", CSL_JSON) is None
    assert await client.content("10.1038/nature12373", BIBTEX) is None


async def test_content_rejects_empty_media_type(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="non-empty"):
        await client.content("10.1038/nature12373", "  ")
    assert not httpx_mock.get_requests()


async def test_content_rejects_a_malformed_doi_before_sending(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="Not a DOI name"):
        await client.content("nonsense", CSL_JSON)
    assert not httpx_mock.get_requests()


async def test_content_percent_encodes_the_doi(client, httpx_mock):
    httpx_mock.add_response(text="@article{x}", headers={"content-type": BIBTEX})
    await client.content("https://doi.org/10.1000/res%23test", BIBTEX)
    assert last_request(httpx_mock).url.raw_path == b"/10.1000/res%23test"


async def test_content_raises_on_a_body_that_fails_its_model(client, httpx_mock):
    httpx_mock.add_response(
        json=["not", "an", "item"], headers={"content-type": CSL_JSON}
    )
    with pytest.raises(ValidationError, match="CslItem") as exc_info:
        await client.content("10.1038/nature12373", CSL_JSON)
    assert exc_info.value.response is not None
    assert exc_info.value.status_code == 200
    assert exc_info.value.request is not None


async def test_raw_returns_bytes_without_parsing(client, httpx_mock):
    body = load_fixture("redirect_crossref.html")
    httpx_mock.add_response(status_code=302, text=body)
    payload = await client.raw("10.1038/nature12373", CSL_JSON)
    assert isinstance(payload, bytes)
    assert b"Handle Redirect" in payload
    assert last_request(httpx_mock).headers["accept"] == CSL_JSON


async def test_raw_keeps_redirects_off_by_default(client, httpx_mock):
    """Without an explicit flag, the 302 itself is returned."""
    httpx_mock.add_response(
        status_code=302,
        headers={"Location": "https://data.crosscite.org/x"},
        text=load_fixture("redirect_datacite.html"),
    )
    payload = await client.raw("10.5281/zenodo.1238808", DATACITE_JSON)
    assert b"data.crosscite.org" in payload
    assert len(httpx_mock.get_requests()) == 1


async def test_raw_can_follow_redirects(client, httpx_mock):
    httpx_mock.add_response(
        status_code=302,
        headers={"Location": "https://api.crossref.org/v1/works/x/transform"},
        text=load_fixture("redirect_crossref.html"),
    )
    httpx_mock.add_response(json=CSL)
    payload = await client.raw("10.1038/nature12373", CSL_JSON, follow_redirects=True)
    assert b"Nanometre" in payload
    assert len(httpx_mock.get_requests()) == 2


async def test_raw_rejects_empty_media_type(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="non-empty"):
        await client.raw("10.1038/nature12373", "")
    assert not httpx_mock.get_requests()
