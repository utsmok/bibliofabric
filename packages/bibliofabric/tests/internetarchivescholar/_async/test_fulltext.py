"""The full-text lookup: the redirect, the two misses, and the DOI-then-PMID retry."""

import pytest

from bibliofabric import APIError, ConfigurationError, NotFoundError
from bibliofabric.internetarchivescholar import NoFulltextError, ReleaseNotFoundError

from ..conftest import API, DOI, JSON, PMID, UPPER_DOI, WAYBACK, load_fixture, url

LOOKUP = f"{API}/release/lookup/fulltext"
NO_COPY_DOI = "10.1016/j.cell.2024.01.001"
NO_RELEASE = load_fixture("error_404_no_release.json")
NO_FULLTEXT = load_fixture("error_404_no_fulltext.json")
NO_RELEASE_PMID = {"message": f"no release found with pmid of {PMID}"}


def requests(httpx_mock):
    return httpx_mock.get_requests()


async def test_the_redirect_becomes_a_capture_and_is_not_followed(client, httpx_mock):
    httpx_mock.add_response(
        url=url(LOOKUP, id_type="doi", id_value=DOI),
        status_code=302,
        headers={"Location": WAYBACK},
    )
    capture = await client.releases.lookup_fulltext("doi", DOI)
    assert capture.capture_url == WAYBACK
    assert capture.timestamp == "20171112043533"
    assert capture.original_url == "https://core.ac.uk/download/pdf/12211618.pdf"
    assert capture.captured_at is not None and capture.captured_at.year == 2017
    assert capture.raw_url.endswith(
        "20171112043533id_/https://core.ac.uk/download/pdf/12211618.pdf"
    )
    request = requests(httpx_mock)[0]
    assert request.method == "GET"
    assert request.url.params["id_type"] == "doi"
    assert request.url.params["id_value"] == DOI
    assert request.headers["accept"] == "application/json"
    assert len(requests(httpx_mock)) == 1


async def test_a_location_that_already_carries_the_raw_modifier_is_kept(
    client, httpx_mock
):
    raw = "https://web.archive.org/web/20250702210425id_/https://example.org/esm.pdf"
    httpx_mock.add_response(
        url=url(LOOKUP, id_type="pmcid", id_value="PMC4221854"),
        status_code=302,
        headers={"Location": raw},
    )
    capture = await client.releases.lookup_fulltext("pmcid", "PMC4221854")
    assert capture.raw_url == raw
    assert capture.captured_at is not None and capture.captured_at.year == 2025
    assert requests(httpx_mock)[0].url.params["id_value"] == "PMC4221854"


async def test_a_relative_location_resolves_against_the_lookup(client, httpx_mock):
    httpx_mock.add_response(
        url=url(LOOKUP, id_type="doi", id_value=DOI),
        status_code=302,
        headers={"Location": "/web/2020/https://a.org/x.pdf"},
    )
    capture = await client.releases.lookup_fulltext("doi", DOI)
    assert (
        capture.capture_url
        == "https://scholar.archive.org/web/2020/https://a.org/x.pdf"
    )
    # The target is not a Wayback capture, so it carries no timestamp.
    assert capture.timestamp is None and capture.original_url is None


async def test_an_unknown_identifier_raises_release_not_found(client, httpx_mock):
    httpx_mock.add_response(
        url=url(LOOKUP, id_type="doi", id_value=UPPER_DOI),
        status_code=404,
        json=NO_RELEASE,
        headers=JSON,
    )
    with pytest.raises(
        ReleaseNotFoundError, match="no release found with doi of"
    ) as caught:
        await client.releases.lookup_fulltext("doi", UPPER_DOI)
    assert isinstance(caught.value, NotFoundError)
    assert caught.value.body == NO_RELEASE
    assert requests(httpx_mock)[0].url.params["id_value"] == UPPER_DOI


async def test_a_known_release_without_a_copy_raises_no_fulltext(client, httpx_mock):
    httpx_mock.add_response(
        url=url(LOOKUP, id_type="doi", id_value=NO_COPY_DOI),
        status_code=404,
        json=NO_FULLTEXT,
        headers=JSON,
    )
    with pytest.raises(NoFulltextError, match="no fulltext for doi:") as caught:
        await client.releases.lookup_fulltext("doi", "10.1016/j.cell.2024.01.001")
    assert isinstance(caught.value, NotFoundError)
    assert not isinstance(caught.value, ReleaseNotFoundError)


async def test_another_404_message_stays_a_plain_not_found(client, httpx_mock):
    httpx_mock.add_response(
        url=url(LOOKUP, id_type="doi", id_value=DOI),
        status_code=404,
        json={"message": "gone"},
        headers=JSON,
    )
    with pytest.raises(NotFoundError) as caught:
        await client.releases.lookup_fulltext("doi", DOI)
    assert type(caught.value) is NotFoundError


async def test_an_unreadable_404_body_stays_a_plain_not_found(client, httpx_mock):
    httpx_mock.add_response(
        url=url(LOOKUP, id_type="doi", id_value=DOI),
        status_code=404,
        text="<html>nope</html>",
    )
    with pytest.raises(NotFoundError) as caught:
        await client.releases.lookup_fulltext("doi", DOI)
    assert type(caught.value) is NotFoundError


@pytest.mark.parametrize(
    "answer",
    [
        {"status_code": 302, "headers": {}},
        {"status_code": 302, "headers": {"Location": ""}},
        {"status_code": 200, "json": {"message": "odd"}, "headers": JSON},
        {"status_code": 204},
    ],
)
async def test_an_answer_that_is_not_a_redirect_to_somewhere_raises(
    client, httpx_mock, answer
):
    httpx_mock.add_response(url=url(LOOKUP, id_type="doi", id_value=DOI), **answer)
    with pytest.raises(APIError, match="instead of a redirect"):
        await client.releases.lookup_fulltext("doi", DOI)


async def test_a_bad_id_type_or_a_blank_value_raises_before_the_request(
    client, httpx_mock
):
    with pytest.raises(ConfigurationError, match="looks an entity up by one of"):
        await client.releases.lookup_fulltext("isbn", "123")
    with pytest.raises(ConfigurationError, match="non-empty"):
        await client.releases.lookup_fulltext("doi", "  ")
    assert requests(httpx_mock) == []


async def test_fulltext_asks_by_the_lower_cased_doi_then_by_pmid_when_unknown(
    client, httpx_mock
):
    httpx_mock.add_response(
        url=url(LOOKUP, id_type="doi", id_value=DOI),
        status_code=404,
        json=NO_RELEASE,
        headers=JSON,
    )
    httpx_mock.add_response(
        url=url(LOOKUP, id_type="pmid", id_value=PMID),
        status_code=302,
        headers={"Location": WAYBACK},
    )
    capture = await client.releases.fulltext(doi=UPPER_DOI, pmid=PMID)
    assert capture.capture_url == WAYBACK
    sent = requests(httpx_mock)
    assert [dict(r.url.params) for r in sent] == [
        {"id_type": "doi", "id_value": DOI},
        {"id_type": "pmid", "id_value": PMID},
    ]


async def test_fulltext_stops_at_a_release_that_holds_no_copy(client, httpx_mock):
    httpx_mock.add_response(
        url=url(LOOKUP, id_type="doi", id_value=DOI),
        status_code=404,
        json=NO_FULLTEXT,
        headers=JSON,
    )
    with pytest.raises(NoFulltextError):
        await client.releases.fulltext(doi=DOI, pmid=PMID)
    assert len(requests(httpx_mock)) == 1


async def test_fulltext_with_a_doi_alone_does_not_ask_twice(client, httpx_mock):
    httpx_mock.add_response(
        url=url(LOOKUP, id_type="doi", id_value=DOI),
        status_code=404,
        json=NO_RELEASE,
        headers=JSON,
    )
    with pytest.raises(ReleaseNotFoundError):
        await client.releases.fulltext(doi=DOI)
    assert len(requests(httpx_mock)) == 1


async def test_fulltext_with_a_pmid_alone_asks_once(client, httpx_mock):
    httpx_mock.add_response(
        url=url(LOOKUP, id_type="pmid", id_value=PMID),
        status_code=404,
        json=NO_RELEASE_PMID,
        headers=JSON,
    )
    with pytest.raises(ReleaseNotFoundError, match="pmid of"):
        await client.releases.fulltext(pmid=PMID)
    assert dict(requests(httpx_mock)[0].url.params) == {
        "id_type": "pmid",
        "id_value": PMID,
    }


async def test_fulltext_without_an_identifier_raises(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="needs a doi or a pmid"):
        await client.releases.fulltext()
    assert requests(httpx_mock) == []


async def test_the_raw_lookup_is_case_sensitive_and_by_doi_is_not(client, httpx_mock):
    """The route answers an upper-case DOI as unknown; ``by_doi`` lower-cases."""
    httpx_mock.add_response(
        url=url(LOOKUP, id_type="doi", id_value=UPPER_DOI),
        status_code=404,
        json=NO_RELEASE,
        headers=JSON,
    )
    with pytest.raises(ReleaseNotFoundError):
        await client.releases.lookup_fulltext("doi", UPPER_DOI)
    release = load_fixture("release.json")
    httpx_mock.add_response(
        url=url(f"{API}/release/lookup", id_type="doi", id_value=DOI),
        status_code=200,
        json=release,
        headers=JSON,
    )
    httpx_mock.add_response(
        url=url(LOOKUP, id_type="doi", id_value=DOI),
        status_code=302,
        headers={"Location": WAYBACK},
    )
    got = await client.releases.by_doi(f"https://doi.org/{UPPER_DOI}")
    capture = await client.releases.fulltext(doi=UPPER_DOI)
    assert got.doi == DOI and capture.capture_url == WAYBACK
    sent = requests(httpx_mock)
    assert [r.url.params["id_value"] for r in sent] == [UPPER_DOI, DOI, DOI]
