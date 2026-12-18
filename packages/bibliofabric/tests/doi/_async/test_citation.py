"""Formatted citations: ``citation()`` and the batch ``citations()``."""

import re

import pytest

from bibliofabric import APIError, ConfigurationError, NotFoundError
from bibliofabric.doi import BIBTEX, CSL_JSON, RIS, CslItem

from ..conftest import load_fixture

CSL = load_fixture("cn_crossref_csl.json")
BIBTEX_BODY = load_fixture("cn_crossref_bibtex.bib")
RIS_BODY = load_fixture("cn_crossref_ris.txt")
APA_BODY = (
    "Cross, S., et al. (2013). Nanometre-scale thermometry in a living cell. "
    "Nature. https://doi.org/10.1038/nature12373"
)

#: One answer per DOI, for the batch tests.
ANSWERS = {
    "10.1038/nature12373": APA_BODY,
    "10.5281/zenodo.1238808": BIBTEX_BODY,
    "10.1400/56174": RIS_BODY,
}


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


async def test_citation_defaults_to_the_apa_style(client, httpx_mock):
    httpx_mock.add_response(
        text=APA_BODY, headers={"content-type": "text/x-bibliography; charset=utf-8"}
    )
    citation = await client.citation("10.1038/nature12373")
    assert citation == APA_BODY
    assert (
        last_request(httpx_mock).headers["accept"] == "text/x-bibliography; style=apa"
    )


async def test_citation_sends_any_csl_style_name(client, httpx_mock):
    httpx_mock.add_response(
        text=APA_BODY, headers={"content-type": "text/x-bibliography"}
    )
    citation = await client.citation("10.1038/nature12373", "chicago-author-date")
    assert citation == APA_BODY
    assert (
        last_request(httpx_mock).headers["accept"]
        == "text/x-bibliography; style=chicago-author-date"
    )


async def test_citation_returns_bibtex(client, httpx_mock):
    httpx_mock.add_response(text=BIBTEX_BODY, headers={"content-type": BIBTEX})
    citation = await client.citation("10.1038/nature12373", "bibtex")
    assert citation.strip().startswith("@article")
    assert last_request(httpx_mock).headers["accept"] == BIBTEX


async def test_citation_returns_ris(client, httpx_mock):
    httpx_mock.add_response(text=RIS_BODY, headers={"content-type": RIS})
    citation = await client.citation("10.1038/nature12373", "ris")
    assert citation.startswith("TY  - JOUR")
    assert last_request(httpx_mock).headers["accept"] == RIS


async def test_citation_returns_the_csl_item(client, httpx_mock):
    httpx_mock.add_response(json=CSL, headers={"content-type": CSL_JSON})
    citation = await client.citation("10.1038/nature12373", "csl-json")
    assert isinstance(citation, CslItem)
    assert citation.title == "Nanometre-scale thermometry in a living cell"
    assert last_request(httpx_mock).headers["accept"] == CSL_JSON


async def test_citation_named_formats_match_case_insensitively(client, httpx_mock):
    httpx_mock.add_response(text=BIBTEX_BODY, headers={"content-type": BIBTEX})
    citation = await client.citation("10.1038/nature12373", "BibTeX")
    assert citation.strip().startswith("@article")
    assert last_request(httpx_mock).headers["accept"] == BIBTEX


async def test_a_blank_format_raises_without_request(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="non-empty"):
        await client.citation("10.1038/nature12373", "  ")
    assert not httpx_mock.get_requests()


async def test_an_unknown_doi_raises_not_found(client, httpx_mock):
    httpx_mock.add_response(status_code=404, text="DOI not found")
    with pytest.raises(NotFoundError):
        await client.citation("10.9999/nope")
    assert last_request(httpx_mock).url.path == "/10.9999/nope"


async def test_an_unsupported_format_raises_api_error(client, httpx_mock):
    """The registration agency answers HTTP 406 for formats it does not serve."""
    httpx_mock.add_response(status_code=406, text="No acceptable resource available.")
    with pytest.raises(APIError) as exc_info:
        await client.citation("10.1038/nature12373", "bibtex")
    assert exc_info.value.status_code == 406


async def test_no_metadata_raises_not_found(client, httpx_mock):
    httpx_mock.add_response(status_code=204)
    with pytest.raises(NotFoundError, match="HTTP 204"):
        await client.citation("10.1038/nature12373")


async def test_citations_preserve_the_request_order(client, httpx_mock):
    # Match by URL: the sync twin fetches in threads, so requests may go out of order.
    for doi, answer in ANSWERS.items():
        httpx_mock.add_response(
            url=re.compile(rf".*/{re.escape(doi)}$"),
            text=answer,
            headers={"content-type": BIBTEX},
        )
    citations = await client.citations(list(ANSWERS), "bibtex")
    assert sorted(ANSWERS) == sorted(
        r.url.path.removeprefix("/") for r in httpx_mock.get_requests()
    )
    assert citations == list(ANSWERS.values())


async def test_citations_accept_one_doi_string(client, httpx_mock):
    httpx_mock.add_response(
        text=APA_BODY, headers={"content-type": "text/x-bibliography"}
    )
    citations = await client.citations("10.1038/nature12373")
    assert citations == [APA_BODY]


async def test_citations_without_dois_raises(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="at least one DOI"):
        await client.citations([])
    assert not httpx_mock.get_requests()


async def test_citations_reject_a_nonpositive_concurrency(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="positive"):
        await client.citations(["10.1038/nature12373"], concurrency=0)
    assert not httpx_mock.get_requests()


async def test_citations_raise_on_the_first_failure(client, httpx_mock):
    httpx_mock.add_response(
        text=APA_BODY, headers={"content-type": "text/x-bibliography"}
    )
    httpx_mock.add_response(status_code=404, text="DOI not found")
    httpx_mock.add_response(
        text=APA_BODY, headers={"content-type": "text/x-bibliography"}
    )
    with pytest.raises(NotFoundError):
        await client.citations(["10.1038/nature12373", "10.9999/nope", "10.1400/56174"])
    assert len(httpx_mock.get_requests()) >= 2
