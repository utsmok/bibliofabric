"""The reference checker against mocked Crossref, OpenAlex, and DOI responses."""

from bibliofabric.exceptions import RateLimitError
from bibliofabric.references._async.checker import check_references, checked_bibtex
from bibliofabric.references.models import ReferenceInput, parse_citation

from .conftest import fixture

DOI = "10.1038/nature12373"
TITLE = "Nanometre-scale thermometry in a living cell"


def _reference(
    *,
    doi: str | None = DOI,
    title: str | None = TITLE,
    authors: tuple[str, ...] = ("Kucsko, G.", "Maurer, P. C."),
    year: int | None = 2013,
    venue: str | None = "Nature",
) -> ReferenceInput:
    return ReferenceInput(doi=doi, title=title, authors=authors, year=year, venue=venue)


async def test_doi_reference_verified(
    httpx_mock, crossref_client, openalex_client, doi_client
):
    httpx_mock.add_response(status_code=302)
    httpx_mock.add_response(json=fixture("crossref_work.json"))
    httpx_mock.add_response(json=fixture("openalex_work.json"))
    (result,) = await check_references(
        [_reference()],
        crossref=crossref_client,
        openalex=openalex_client,
        doi=doi_client,
    )
    assert result.status == "verified"
    assert result.label is None
    assert result.error is None
    assert result.discrepancies == ()
    assert [source.source for source in result.sources] == [
        "doi",
        "crossref",
        "openalex",
    ]
    assert all(source.matched for source in result.sources)
    assert result.sources[2].record is not None


async def test_title_only_reference_found_by_search(
    httpx_mock, crossref_client, openalex_client
):
    httpx_mock.add_response(json=fixture("crossref_search.json"))
    httpx_mock.add_response(json=fixture("openalex_search.json"))
    (result,) = await check_references(
        [ReferenceInput(title=TITLE)],
        crossref=crossref_client,
        openalex=openalex_client,
    )
    assert result.status == "verified"
    assert result.label is None
    assert [source.source for source in result.sources] == ["crossref", "openalex"]
    requests = httpx_mock.get_requests()
    assert requests[0].url.params["query.bibliographic"] == TITLE
    assert requests[1].url.params["search"] == TITLE


async def test_author_mismatch_is_major(httpx_mock, crossref_client, openalex_client):
    httpx_mock.add_response(json=fixture("crossref_search.json"))
    httpx_mock.add_response(json=fixture("openalex_search.json"))
    (result,) = await check_references(
        [_reference(doi=None, authors=("Boffin, S.",))],
        crossref=crossref_client,
        openalex=openalex_client,
    )
    assert result.status == "mismatch"
    assert result.label == "major"
    assert result.discrepancies[0].field == "authors"
    assert result.discrepancies[0].severity == "major"
    assert result.discrepancies[0].source == "crossref"


async def test_year_mismatch_is_minor(httpx_mock, crossref_client, openalex_client):
    httpx_mock.add_response(json=fixture("crossref_search.json"))
    httpx_mock.add_response(json=fixture("openalex_search.json"))
    (result,) = await check_references(
        [_reference(doi=None, year=2014)],
        crossref=crossref_client,
        openalex=openalex_client,
    )
    assert result.status == "mismatch"
    assert result.label == "minor"
    assert {(item.field, item.severity) for item in result.discrepancies} == {
        ("year", "minor")
    }


async def test_unknown_doi_is_not_found(
    httpx_mock, crossref_client, openalex_client, doi_client
):
    httpx_mock.add_response(status_code=404)
    (result,) = await check_references(
        [_reference(title=None)],
        crossref=crossref_client,
        openalex=openalex_client,
        doi=doi_client,
    )
    assert result.status == "not_found"
    assert result.label == "major"
    assert result.error is None
    assert result.sources[0].source == "doi"
    assert result.sources[0].matched is False


async def test_rate_limit_surfaces_as_error(
    httpx_mock, crossref_client, openalex_client, doi_client
):
    httpx_mock.add_response(status_code=302)
    httpx_mock.add_response(status_code=429)
    (result,) = await check_references(
        [_reference(title=None)],
        crossref=crossref_client,
        openalex=openalex_client,
        doi=doi_client,
    )
    assert result.status == "error"
    assert result.label is None
    assert isinstance(result.error, RateLimitError)


async def test_checked_bibtex_agrees_with_openalex(
    httpx_mock, crossref_client, openalex_client
):
    httpx_mock.add_response(json=fixture("crossref_work.json"))
    httpx_mock.add_response(json=fixture("openalex_work.json"))
    checked = await checked_bibtex(
        DOI, crossref=crossref_client, openalex=openalex_client
    )
    assert checked.bibtex.startswith("@")
    assert DOI in checked.bibtex
    assert checked.discrepancies == ()
    assert checked.label is None


async def test_checked_bibtex_reports_a_missing_openalex_record(
    httpx_mock, crossref_client, openalex_client
):
    httpx_mock.add_response(json=fixture("crossref_work.json"))
    httpx_mock.add_response(status_code=404)
    checked = await checked_bibtex(
        DOI, crossref=crossref_client, openalex=openalex_client
    )
    assert checked.bibtex.startswith("@")
    assert checked.label == "minor"
    assert checked.discrepancies[0].field == "openalex_record"


async def test_string_input_is_parsed(
    httpx_mock, crossref_client, openalex_client, doi_client
):
    citation = (
        "Kucsko, G., Maurer, P. C., & Yao, N. Y. (2013). Nanometre-scale "
        "thermometry in a living cell. Nature, 500, 54-58."
    )
    httpx_mock.add_response(json=fixture("crossref_search.json"))
    httpx_mock.add_response(json=fixture("openalex_search.json"))
    (result,) = await check_references(
        [citation], crossref=crossref_client, openalex=openalex_client, doi=doi_client
    )
    assert result.reference == parse_citation(citation)
    assert result.status == "verified"
