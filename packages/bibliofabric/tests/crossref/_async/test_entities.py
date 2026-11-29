"""Parsing of real payloads for the journals, funders, members, types,
prefixes, and licenses routes."""

import bibliofabric.crossref
from bibliofabric.crossref import MemberFilters

from .conftest import fixture


async def test_journal_get_accepts_scalar_title(httpx_mock, client):
    httpx_mock.add_response(json=fixture("journal_get.json"))
    journal = await client.journals.get("20493630")
    assert httpx_mock.get_requests()[0].url.path == "/v1/journals/2049-3630"
    assert journal.primary_title == "IEEE Transactions on Image Processing"
    assert journal.counts is not None
    assert journal.counts.total_dois == 13411
    assert journal.issn == ["1057-7149", "1941-0042"]


async def test_journal_list_parses_list_titles(httpx_mock, client):
    httpx_mock.add_response(json=fixture("journal_list.json"))
    page = await client.journals.search(query="neurology", page_size=2)
    assert [journal.primary_title for journal in page.results] == [
        "Journal of Neuroscience Research",
        "Annals of Neurology",
    ]
    assert page.total is not None


async def test_funder_get_parses_hierarchy(httpx_mock, client):
    httpx_mock.add_response(json=fixture("funder_get.json"))
    funder = await client.funders.get("10.13039/100000001")
    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/v1/funders/10.13039/100000001"
    assert request.url.raw_path.split(b"?")[0] == b"/v1/funders/10.13039%2F100000001"
    assert funder.id == "100000001"
    assert funder.name == "National Science Foundation"
    assert set(funder.hierarchy_names) == {"100010608", "100000179", "100014411"}
    assert "100000001" in funder.hierarchy


async def test_funder_list_items(httpx_mock, client):
    httpx_mock.add_response(json=fixture("funder_list.json"))
    page = await client.funders.search(query="national science")
    assert [funder.name for funder in page.results][:2] == [
        "National Science Foundation",
        "Boeing",
    ]


async def test_member_get_parses_prefixes(httpx_mock, client):
    httpx_mock.add_response(json=fixture("member_get.json"))
    member = await client.members.get(1968)
    assert httpx_mock.get_requests()[0].url.path == "/v1/members/1968"
    assert member.id == 1968
    assert member.primary_name == "MDPI AG"
    assert len(member.prefix) == 5


async def test_types(httpx_mock, client):
    httpx_mock.add_response(json=fixture("type_list.json"))
    httpx_mock.add_response(json=fixture("type_get.json"))
    page = await client.types.search()
    assert page.results[0].id == "book-section"
    assert page.results[0].label == "Book Section"
    type_ = await client.types.get("journal-article")
    assert httpx_mock.get_requests()[1].url.path == "/v1/types/journal-article"
    assert type_.label == "Journal Article"


async def test_prefix_get_normalizes_id_uris(httpx_mock, client):
    httpx_mock.add_response(json=fixture("prefix_get.json"))
    prefix = await client.prefixes.get("10.1038")
    assert httpx_mock.get_requests()[0].url.path == "/v1/prefixes/10.1038"
    assert prefix.member == "297"
    assert prefix.prefix == "10.1038"
    assert prefix.name == "Springer Science and Business Media LLC"


async def test_licenses_list(httpx_mock, client):
    httpx_mock.add_response(json=fixture("license_list.json"))
    page = await client.licenses.search(page_size=2)
    assert page.total == 29758
    license_ = page.results[0]
    assert license_.url == "HTTPS://CREATIVECOMMONS.ORG/LICENSES/BY/4.0/"
    assert license_.work_count == 1


async def test_member_filters_accept_integer_counts(httpx_mock, client):
    httpx_mock.add_response(
        json={"status": "ok", "message": {"items": [], "total-results": 0}}
    )
    await client.members.search(
        MemberFilters(backfile_doi_count=100, current_doi_count=50)
    )
    assert (
        httpx_mock.get_requests()[0].url.params["filter"]
        == "backfile-doi-count:100,current-doi-count:50"
    )


def test_top_level_all_exports_resources():
    assert "JournalsResource" in bibliofabric.crossref.__all__
    assert "LicensesResource" in bibliofabric.crossref.__all__
    assert not hasattr(bibliofabric.crossref, "PackageNotFoundError")
