"""Regression tests for signposting review fixes."""

import pytest

from bibliofabric import APIError
from bibliofabric.signposting import (
    SignpostingClient,
    SignpostingLink,
    SignpostingLinksetGroup,
    SignpostingSettings,
    parse_links,
)


def _client(*, base_url: str | None = None) -> SignpostingClient:
    return SignpostingClient(
        settings=SignpostingSettings(_env_file=None, max_requests_per_second=None),
        base_url=base_url,
    )


async def test_relative_linkset_resolves_against_landing_url(httpx_mock) -> None:
    httpx_mock.add_response(
        method="HEAD",
        url="https://repo.example.org/records/1",
        headers={"Link": '</linkset.json>; rel="linkset"'},
    )
    httpx_mock.add_response(
        method="GET",
        url="https://repo.example.org/linkset.json",
        headers={"Content-Type": "application/linkset+json"},
        json={"linkset": [{"anchor": "https://repo.example.org/records/1"}]},
    )
    async with _client() as client:
        result = await client.resolve("https://repo.example.org/records/1")
    assert result.linkset is not None
    assert len(result.linkset.groups) == 1


async def test_resolve_doi_uses_base_url_and_rejects_foreign_linkset(
    httpx_mock,
) -> None:
    httpx_mock.add_response(
        method="HEAD",
        url="https://proxy.example.org/10.1234/abc",
        headers={"Link": '<https://repo.example.org/ls>; rel="linkset"'},
    )
    httpx_mock.add_response(
        method="GET",
        url="https://repo.example.org/ls",
        headers={"Content-Type": "application/json"},
        json={"not_a_linkset": True},
    )
    async with _client(base_url="https://proxy.example.org") as client:
        with pytest.raises(APIError, match="linkset"):
            await client.resolve_doi("10.1234/abc")


def test_parse_links_quotes_and_reserved_attrs_and_group_construction() -> None:
    header = (
        '<https://example.org/a>; rel="item"; title="a < b \\"c\\" > d"; '
        'href="ignored"; media_type="ignored"'
    )
    links = parse_links(header, "https://example.org/")
    assert len(links) == 1
    assert links[0].href == "https://example.org/a"
    group = SignpostingLinksetGroup(
        anchor="https://example.org/",
        links=[SignpostingLink(href="https://example.org/a", rel="item")],
    )
    assert len(group.links) == 1
