"""Request shape and response parsing for the links and info resources."""

import pytest

from bibliofabric import ConfigurationError, NotFoundError

from ..conftest import load_fixture


async def test_related_parses_link_sets(httpx_mock, client):
    body = load_fixture("elink_neighbor.json")
    httpx_mock.add_response(json=body)

    link_sets = await client.links.related(["29141180"], db_to="pmc")

    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/entrez/eutils/elink.fcgi"
    assert request.url.params["dbfrom"] == "pubmed"
    assert request.url.params["db"] == "pmc"
    assert request.url.params["cmd"] == "neighbor"
    assert request.url.params["retmode"] == "json"
    assert len(link_sets) == 1
    link_set = link_sets[0]
    assert link_set.ids == ["29141180"]
    assert [db.linkname for db in link_set.linksetdbs] == [
        db["linkname"] for db in body["linksets"][0]["linksetdbs"]
    ]
    assert link_set.linksetdbs[0].dbto == "pmc"
    assert link_set.linksetdbs[0].links == ["5951725"]


async def test_related_link_name_restriction(httpx_mock, client):
    httpx_mock.add_response(json=load_fixture("elink_neighbor.json"))

    await client.links.related(["29141180"], db_to="pmc", link_name="pubmed_pmc")

    assert httpx_mock.get_requests()[0].url.params["linkname"] == "pubmed_pmc"


async def test_links_reject_empty_ids(httpx_mock, client):
    with pytest.raises(ConfigurationError, match="non-empty uid"):
        await client.links.related([])
    with pytest.raises(ConfigurationError, match="non-empty uid"):
        await client.links.provider_links(["", "  "])
    assert httpx_mock.get_requests() == []


async def test_provider_links_parses_objurls(httpx_mock, client):
    body = load_fixture("elink_prlinks.json")
    httpx_mock.add_response(json=body)

    url_sets = await client.links.provider_links(["29141180"])

    request = httpx_mock.get_requests()[0]
    assert request.url.params["cmd"] == "prlinks"
    assert len(url_sets) == 1
    assert url_sets[0].id == "29141180"
    url = url_sets[0].objurls[0]
    assert url.value.startswith("https://linkinghub.elsevier.com")
    assert url.provider.name == "Elsevier Science"


async def test_database_returns_db_info(httpx_mock, client):
    body = load_fixture("einfo_db.json")
    httpx_mock.add_response(json=body)

    info = await client.info.database("pubmed")

    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/entrez/eutils/einfo.fcgi"
    assert request.url.params["db"] == "pubmed"
    assert request.url.params["retmode"] == "json"
    assert info.dbname == "pubmed"
    assert info.count == body["einforesult"]["dbinfo"][0]["count"]
    assert len(info.fieldlist) == 3
    field = info.fieldlist[0]
    assert field.name == "ALL"
    assert field.isdate is False
    assert field.ishidden is False


async def test_database_unknown_db_raises_not_found(httpx_mock, client):
    httpx_mock.add_response(
        json={"header": {"type": "einfo", "version": "0.3"}, "einforesult": {}}
    )

    with pytest.raises(NotFoundError):
        await client.info.database("nosuchdb")


async def test_databases_lists_db_names(httpx_mock, client):
    httpx_mock.add_response(json=load_fixture("einfo_nodb.json"))

    databases = await client.info.databases()

    request = httpx_mock.get_requests()[0]
    assert "db" not in request.url.params
    assert databases[0] == "pubmed"
