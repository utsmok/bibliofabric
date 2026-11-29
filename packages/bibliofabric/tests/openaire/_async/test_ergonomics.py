"""Ergonomics helpers: relation vocabulary, by_orcid, find_variants, get_fields."""

import pytest

from bibliofabric import ConfigurationError, NotFoundError
from bibliofabric.openaire import RELATION_INVERSES, LinksResource, relation_inverse

from .conftest import json_response, load, params_of

EMPTY_PAGE = {"header": {"numFound": 0}, "results": []}


def test_relation_inverse_pairs():
    assert relation_inverse("Cites") == "IsCitedBy"
    assert relation_inverse("IsCitedBy") == "Cites"
    assert relation_inverse("IsRelatedTo") == "IsRelatedTo"
    assert relation_inverse("NotARelation") is None


def test_relation_vocabulary_matches_relations_info():
    for entry in load("relations_info.json"):
        assert RELATION_INVERSES[entry["relation"]] == entry["inverse"]
        assert RELATION_INVERSES[entry["inverse"]] == entry["relation"]


async def test_by_orcid_normalizes_and_returns_list(httpx_mock, client):
    httpx_mock.add_response(**json_response(load("rp_orcid_page.json")))
    httpx_mock.add_response(**json_response(load("rp_orcid_page.json")))
    results = await client.research_products.by_orcid(
        "https://orcid.org/0000-0002-1825-0097"
    )
    assert await client.research_products.by_orcid("0000-0002-1825-0097", limit=5)
    filters = [params_of(r)["filter"] for r in httpx_mock.get_requests()]
    assert filters == [
        "authorships.author.orcid:0000-0002-1825-0097",
        "authorships.author.orcid:0000-0002-1825-0097",
    ]
    sizes = [params_of(r)["page_size"] for r in httpx_mock.get_requests()]
    assert sizes == ["100", "5"]
    assert [r.id for r in results] == ["dedup_wf_002::288a07aa5a6b71815aadfc57207c5167"]


async def test_find_variants_dedupes_and_keeps_pending(httpx_mock, client):
    httpx_mock.add_response(**json_response(load("org_variants_p1.json")))
    httpx_mock.add_response(**json_response(load("org_variants_p2.json")))
    orgs = await client.organizations.find_variants(["university of twente", "utwente"])
    ids = [org.id for org in orgs]
    assert len(ids) == len(set(ids))
    assert ids.count("openorgs____::5051dc5a570e109474ca2f2d846ebe37") == 1
    assert "pending_org_::447de8613c24e020737a0654146651e8" in ids
    assert "pending_org_::360cda1f7aeed6f2fad3ffccc2503904" in ids
    queries = [params_of(r)["search"] for r in httpx_mock.get_requests()]
    assert queries == ["university of twente", "utwente"]


async def test_find_variants_country_filter(httpx_mock, client):
    httpx_mock.add_response(**json_response(EMPTY_PAGE))
    await client.organizations.find_variants(["twente"], country="NL")
    assert params_of(httpx_mock.get_request())["filter"] == "country:NL"


async def test_get_fields_selects_and_ors_ids(httpx_mock, client):
    httpx_mock.add_response(**json_response(load("rp_select_page.json")))
    ids = [
        "06cdd3ff4700::3c8734759ca685b966b1d737c37daeed",
        "06cdd3ff4700::5369fb2bf6e438896254176095d5b022",
    ]
    records = await client.research_products.get_fields(
        ids, ["id", "mainTitle", "publicationDate"]
    )
    params = params_of(httpx_mock.get_request())
    assert params["select"] == "id,mainTitle,publicationDate"
    assert params["filter"] == "id:" + "|".join(ids)
    assert params["page_size"] == "2"
    assert [record.id for record in records] == ids
    assert records[0].mainTitle


async def test_get_fields_empty_ids_sends_no_request(httpx_mock, client):
    assert await client.research_products.get_fields([], ["id"]) == []
    assert httpx_mock.get_requests() == []


async def test_get_fields_splits_ids_into_batch_size_requests(httpx_mock, client):
    httpx_mock.add_response(**json_response(EMPTY_PAGE), is_reusable=True)
    ids = [f"x::{i}" for i in range(client.research_products.batch_size + 1)]
    await client.research_products.get_fields(ids, ["id"])
    requests = httpx_mock.get_requests()
    assert len(requests) == 2
    assert params_of(requests[1])["filter"] == f"id:{ids[-1]}"


async def test_get_fields_rejects_empty_fields_and_normalizes_ids(httpx_mock, client):
    with pytest.raises(ConfigurationError, match="at least one field"):
        await client.research_products.get_fields(["x::1"], [])
    httpx_mock.add_response(**json_response(load("rp_select_page.json")))
    await client.research_products.get_fields(
        [" 06cdd3ff4700::3c8734759ca685b966b1d737c37daeed ", ""],
        ["id", "mainTitle"],
    )
    assert (
        params_of(httpx_mock.get_request())["filter"]
        == "id:06cdd3ff4700::3c8734759ca685b966b1d737c37daeed"
    )


async def test_by_orcid_paginates_above_100_and_zero_limit(httpx_mock, client):
    assert await client.research_products.by_orcid("0000-0002-1825-0097", limit=0) == []
    assert httpx_mock.get_requests() == []

    p1 = {
        "header": {"numFound": 150, "pageSize": 100, "nextCursor": "c2"},
        "results": [{"id": f"a::{i}", "type": "publication"} for i in range(100)],
    }
    p2 = {
        "header": {"numFound": 150, "pageSize": 100},
        "results": [{"id": f"b::{i}", "type": "publication"} for i in range(50)],
    }
    httpx_mock.add_response(**json_response(p1))
    httpx_mock.add_response(**json_response(p2))
    results = await client.research_products.by_orcid("0000-0002-1825-0097", limit=120)
    assert len(results) == 120
    reqs = httpx_mock.get_requests()
    assert params_of(reqs[0])["page_size"] == "100"
    assert params_of(reqs[0])["cursor"] == "*"
    assert params_of(reqs[1])["cursor"] == "c2"


async def test_find_variants_forwards_page_size(httpx_mock, client):
    httpx_mock.add_response(**json_response(EMPTY_PAGE))
    await client.organizations.find_variants(["twente"], page_size=50)
    assert params_of(httpx_mock.get_request())["page_size"] == "50"


async def test_item_path_accepts_int_and_rejects_empty(client):
    assert client.research_products._item_path(12345) == "v3/research-products/12345"
    with pytest.raises(ConfigurationError, match="non-empty id"):
        client.research_products._item_path("   ")


async def test_product_get_resolves_doi_through_ids_filter(httpx_mock, client):
    httpx_mock.add_response(**json_response(load("rp_page.json")))
    record = await client.research_products.get("https://doi.org/10.1038/Nature12373")
    params = params_of(httpx_mock.get_request())
    assert params["filter"] == "ids.doi:10.1038/nature12373"
    assert params["page_size"] == "1"
    assert record.id


async def test_product_get_raises_not_found_for_unknown_doi(httpx_mock, client):
    httpx_mock.add_response(**json_response(EMPTY_PAGE))
    with pytest.raises(NotFoundError):
        await client.research_products.get("10.1234/missing")
    path = httpx_mock.get_request().url.path
    assert path.endswith("/v4/research-products")


async def test_person_get_resolves_orcid_through_ids_original(httpx_mock, client):
    httpx_mock.add_response(**json_response(load("persons_page.json")))
    person = await client.persons.get("0000-0002-1825-0097")
    params = params_of(httpx_mock.get_request())
    assert params["filter"] == "ids.original:0000-0002-1825-0097"
    assert params["page_size"] == "1"
    assert person.id


async def test_person_get_raises_not_found_for_unknown_orcid(httpx_mock, client):
    httpx_mock.add_response(**json_response(EMPTY_PAGE))
    with pytest.raises(NotFoundError):
        await client.persons.get("https://orcid.org/0000-0002-1825-0097")
    assert httpx_mock.get_request().url.path.endswith("/v4/persons")


async def test_get_still_accepts_internal_ids(httpx_mock, client):
    httpx_mock.add_response(**json_response(load("rp_by_id.json")))
    record = await client.research_products.get(
        "doi_dedup___::f1fa2076e55135dec9460db8704912d7"
    )
    path = httpx_mock.get_request().url.path
    assert path.endswith(
        "/v3/research-products/doi_dedup___::f1fa2076e55135dec9460db8704912d7"
    )
    assert record.id


async def test_links_resource_by_id_methods_raise_without_request(httpx_mock, client):
    links = LinksResource(client)
    with pytest.raises(ConfigurationError, match="search_links"):
        await links.get("rel::1")
    with pytest.raises(ConfigurationError, match="search_links"):
        await links.exists("rel::1")
    with pytest.raises(ConfigurationError, match="search_links"):
        await links.batch_get(["rel::1"])
    assert httpx_mock.get_requests() == []
