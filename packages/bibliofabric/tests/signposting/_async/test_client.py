"""The resolve and resolve_doi flows against mocked transports."""

import pytest

from bibliofabric import (
    APIError,
    ConfigurationError,
    NotFoundError,
)

from ..conftest import DOI_URL, LANDING_URL, load_json, load_text

LINKSET_URL = (
    "https://dataverse.nl/api/datasets/:persistentId/versions/1.0/linkset"
    "?persistentId=doi:10.34894/SRSB8I"
)


def register_landing(httpx_mock, link_header=..., status=200):
    headers = {"content-type": "text/html"}
    if link_header is not ...:
        headers["Link"] = link_header
    httpx_mock.add_response(status_code=status, headers=headers)


async def test_resolve_doi_follows_the_chain_and_the_linkset(client, httpx_mock):
    httpx_mock.add_response(
        status_code=302,
        headers={"Location": LANDING_URL},
        text="Handle Redirect",
    )
    register_landing(httpx_mock, load_text("dataverse_link_header.txt"))
    httpx_mock.add_response(
        json=load_json("dataverse_linkset.json"),
        headers={"content-type": "application/json;charset=UTF-8"},
    )

    result = await client.resolve_doi("10.34894/SRSB8I")

    assert result.url == LANDING_URL
    assert result.status == 200
    assert [link.href for link in result.cite_as] == ["https://doi.org/10.34894/SRSB8I"]
    assert len(result.items) == 2
    assert len(result.describedby) == 3
    assert [link.href for link in result.types] == [
        "https://schema.org/AboutPage",
        "https://schema.org/Dataset",
    ]
    assert [link.href for link in result.licenses] == [
        "http://creativecommons.org/publicdomain/zero/1.0"
    ]
    assert result.linkset_url == LINKSET_URL
    assert result.linkset is not None
    assert len(result.linkset.groups) == 3
    assert len(result.linkset.groups[0].links) == 19
    methods = [
        (request.method, str(request.url)) for request in httpx_mock.get_requests()
    ]
    assert methods == [
        ("HEAD", DOI_URL),
        ("HEAD", LANDING_URL),
        ("GET", LINKSET_URL),
    ]
    linkset_request = httpx_mock.get_requests()[-1]
    assert linkset_request.headers["accept"] == (
        "application/linkset+json, application/linkset"
    )


async def test_resolve_accepts_a_landing_page_url_directly(client, httpx_mock):
    register_landing(httpx_mock, load_text("zenodo_link_header.txt"))
    httpx_mock.add_response(
        json=load_json("zenodo_linkset.json"),
        headers={"content-type": "application/linkset+json"},
    )

    zenodo_landing = "https://zenodo.org/records/1238808"
    result = await client.resolve(zenodo_landing)

    assert result.url == zenodo_landing
    assert len(result.describedby) == 15
    assert result.linkset.groups[0].anchor == zenodo_landing
    assert all(request.method == "HEAD" for request in httpx_mock.get_requests()[:1])


async def test_head_405_falls_back_to_get(client, httpx_mock):
    httpx_mock.add_response(status_code=405, headers={"allow": "GET"})
    register_landing(httpx_mock, '<https://example.org/persistent>; rel="cite-as"')

    result = await client.resolve("https://example.org/page")

    assert result.status == 200
    assert [link.rel for link in result.links] == ["cite-as"]
    assert result.linkset is None
    methods = [request.method for request in httpx_mock.get_requests()]
    assert methods == ["HEAD", "GET"]
    assert str(httpx_mock.get_requests()[1].url) == "https://example.org/page"


async def test_a_see_other_hop_switches_to_get(client, httpx_mock):
    httpx_mock.add_response(
        status_code=303, headers={"Location": "https://example.org/landing"}
    )
    register_landing(httpx_mock, '<https://example.org/persistent>; rel="cite-as"')

    result = await client.resolve("https://example.org/page")

    assert result.url == "https://example.org/landing"
    methods = [request.method for request in httpx_mock.get_requests()]
    assert methods == ["HEAD", "GET"]


async def test_a_relative_location_resolves_against_the_hop(client, httpx_mock):
    httpx_mock.add_response(status_code=302, headers={"Location": "landing.html"})
    register_landing(httpx_mock, '<https://example.org/persistent>; rel="cite-as"')

    result = await client.resolve("https://example.org/dir/page")

    assert result.url == "https://example.org/dir/landing.html"


async def test_unknown_doi_raises_not_found(client, httpx_mock):
    httpx_mock.add_response(
        status_code=404,
        text="<!DOCTYPE html><html><title>Error: DOI Not Found</title></html>",
        headers={"content-type": "text/html"},
    )
    with pytest.raises(NotFoundError):
        await client.resolve_doi("10.9999/nope")


async def test_a_malformed_doi_raises_before_sending(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="Not a DOI name"):
        await client.resolve_doi("nonsense")
    assert not httpx_mock.get_requests()


async def test_a_relative_url_raises_before_sending(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="landing page URL"):
        await client.resolve("/only/a/path")
    assert not httpx_mock.get_requests()


async def test_a_redirect_without_location_raises(client, httpx_mock):
    httpx_mock.add_response(status_code=302)
    with pytest.raises(APIError, match="no Location header"):
        await client.resolve("https://example.org/page")


async def test_too_many_redirect_hops_raise(client, httpx_mock):
    for _ in range(10):
        httpx_mock.add_response(
            status_code=302, headers={"Location": "https://example.org/next"}
        )
    with pytest.raises(APIError, match="redirect hops"):
        await client.resolve("https://example.org/page")


async def test_a_landing_page_without_signposting_stays_empty(client, httpx_mock):
    register_landing(httpx_mock)
    result = await client.resolve("https://example.org/page")
    assert result.links == []
    assert result.link_urls == {}
    assert result.linkset_url is None
    assert result.linkset is None
    assert len(httpx_mock.get_requests()) == 1


async def test_a_citef_linkset_answer_parses_as_text(client, httpx_mock):
    httpx_mock.add_response(
        status_code=302, headers={"Location": "https://example.org/landing"}
    )
    register_landing(
        httpx_mock,
        '<https://example.org/links/resource1>; rel="linkset"; type="application/linkset"',
    )
    body = (
        "<https://authors.example.net/johndoe>\n"
        '   ; rel="author"\n'
        '   ; type="application/rdf+xml"\n'
        '   ; anchor="https://example.org/resource1"'
    )
    httpx_mock.add_response(text=body, headers={"content-type": "application/linkset"})

    result = await client.resolve("https://example.org/page")

    assert result.linkset is not None
    assert len(result.linkset.groups) == 1
    authors = result.linkset.groups[0].authors
    assert [link.href for link in authors] == ["https://authors.example.net/johndoe"]
    assert authors[0].media_type == "application/rdf+xml"


async def test_a_foreign_linkset_answer_raises(client, httpx_mock):
    register_landing(
        httpx_mock,
        '<https://example.org/linkset>; rel="linkset"; type="text/html"',
    )
    httpx_mock.add_response(
        text="<html>not a link set</html>", headers={"content-type": "text/html"}
    )
    with pytest.raises(APIError, match="link set server answered"):
        await client.resolve("https://example.org/page")


async def test_a_dead_linkset_link_raises(client, httpx_mock):
    register_landing(
        httpx_mock,
        '<https://example.org/linkset>; rel="linkset"; type="application/linkset+json"',
    )
    httpx_mock.add_response(status_code=404, text="gone")
    with pytest.raises(NotFoundError):
        await client.resolve("https://example.org/page")
