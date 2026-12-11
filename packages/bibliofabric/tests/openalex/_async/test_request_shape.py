"""Outgoing request shape: paths, params, filter syntax, paging, batching."""

import pytest

from bibliofabric import (
    APIError,
    ConfigurationError,
    Page,
    QuotaExhaustedError,
    RateLimitError,
)
from bibliofabric.openalex import (
    AwardsFilters,
    FundersFilters,
    InstitutionsFilters,
    KeywordsFilters,
    LinksFilters,
    LocationsFilters,
    OpenAlexClient,
    PublishersFilters,
    SourcesFilters,
    TopicsFilters,
    WorksFilters,
)

from ..conftest import BASE_URL, entity, envelope, load_fixture

WORK = load_fixture("work.json")


def last_params(httpx_mock) -> dict[str, str]:
    request = httpx_mock.get_requests()[-1]
    return dict(request.url.params)


async def test_get_uses_entity_path(client, httpx_mock):
    httpx_mock.add_response(json=WORK)
    work = await client.works.get("W2741809807")
    assert work.id == WORK["id"]
    assert httpx_mock.get_requests()[-1].url.path == "/works/W2741809807"


async def test_get_normalizes_url_ids(client, httpx_mock):
    httpx_mock.add_response(json=WORK)
    await client.works.get("https://openalex.org/W2741809807")
    assert httpx_mock.get_requests()[-1].url.path == "/works/W2741809807"


@pytest.mark.parametrize(
    "raw_doi",
    [
        "10.7717/peerj.4375",
        "https://doi.org/10.7717/PeerJ.4375",
        "doi:10.7717/PEERJ.4375",
    ],
)
async def test_get_doi_singleton_uses_free_doi_prefix(client, httpx_mock, raw_doi):
    httpx_mock.add_response(json=WORK)
    await client.works.get(raw_doi)
    request = httpx_mock.get_requests()[-1]
    assert request.url.path == "/works/doi:10.7717/peerj.4375"
    assert request.url.raw_path.startswith(b"/works/doi%3A10.7717%2Fpeerj.4375")


async def test_get_external_ids_preserve_namespace_prefix(client, httpx_mock):
    httpx_mock.add_response(json=entity("A1"))
    await client.authors.get("https://orcid.org/0000-0001-6187-6610")
    assert httpx_mock.get_requests()[-1].url.raw_path.startswith(
        b"/authors/orcid%3A0000-0001-6187-6610"
    )

    httpx_mock.add_response(json=entity("I1"))
    await client.institutions.get("https://ror.org/02nr0ka47")
    assert httpx_mock.get_requests()[-1].url.raw_path.startswith(
        b"/institutions/ror%3A02nr0ka47"
    )

    httpx_mock.add_response(json=entity("S1"))
    await client.sources.get("0028-0836")
    assert httpx_mock.get_requests()[-1].url.raw_path.startswith(
        b"/sources/issn%3A0028-0836"
    )

    httpx_mock.add_response(json=entity("W1"))
    await client.works.get("pmid:29456894")
    assert httpx_mock.get_requests()[-1].url.raw_path.startswith(
        b"/works/pmid%3A29456894"
    )


async def test_search_params_shape(client, httpx_mock):
    httpx_mock.add_response(json=envelope([]))
    await client.works.search(
        {"publication_year": 2024, "is_oa": True},
        query="open science",
        sort="display_name:asc",
        select=["id", "title"],
        page=2,
        page_size=10,
    )
    params = last_params(httpx_mock)
    assert params["filter"] == "publication_year:2024,is_oa:true"
    assert params["search"] == "open science"
    assert params["sort"] == "display_name:asc"
    assert params["select"] == "id,title"
    assert params["per_page"] == "10"
    assert params["page"] == "2"


async def test_search_page_size_capped_at_100(client, httpx_mock):
    httpx_mock.add_response(json=envelope([]))
    await client.works.search(page_size=500)
    assert last_params(httpx_mock)["per_page"] == "100"


async def test_search_basic_paging_guards(client):
    with pytest.raises(ConfigurationError, match="10000"):
        await client.works.search(page=101, page_size=100)
    with pytest.raises(ConfigurationError, match="combine"):
        await client.works.search(page=1, cursor="*")
    with pytest.raises(ConfigurationError, match="page_size must be at least 1"):
        await client.works.search(page_size=0)
    with pytest.raises(ConfigurationError, match="page must be"):
        await client.works.search(page=0)


@pytest.mark.parametrize(
    ("filters", "expected_filters"),
    [
        pytest.param(
            WorksFilters(authorships_author_id="A123", is_oa=True),
            {"is_oa:true", "authorships.author.id:A123"},
            id="dot-aliases",
        ),
        pytest.param(
            WorksFilters(has_parent_work=True, parent_works_link_type="subwork"),
            {"has_parent_work:true", "parent_works.link_type:subwork"},
            id="part-of-link-type",
        ),
    ],
)
async def test_works_filter_models_serialize_alias_params(
    client, httpx_mock, filters, expected_filters
):
    # The order of filter parameters is not part of the contract.
    httpx_mock.add_response(json=envelope([]))
    await client.works.search(filters)
    assert set(last_params(httpx_mock)["filter"].split(",")) == expected_filters


async def test_list_values_become_pipe_joined_or(client, httpx_mock):
    httpx_mock.add_response(json=envelope([]))
    await client.works.search({"openalex": ["W1", "W2", "W3"]})
    assert last_params(httpx_mock)["filter"] == "openalex:W1|W2|W3"


async def test_doi_filter_values_are_normalized(client, httpx_mock):
    httpx_mock.add_response(json=envelope([]))
    await client.works.search({"doi": "https://doi.org/10.1234/ABC"})
    assert last_params(httpx_mock)["filter"] == "doi:10.1234/abc"

    httpx_mock.add_response(json=envelope([]))
    await client.awards.search(
        AwardsFilters(funder_doi="https://doi.org/10.13039/100000065")
    )
    assert last_params(httpx_mock)["filter"] == "funder.doi:10.13039/100000065"


async def test_filter_serialization_skips_none_empty_and_handles_sets(
    client, httpx_mock
):
    httpx_mock.add_response(json=envelope([]))
    await client.works.search(
        {
            "publication_year": 2024,
            "is_oa": None,
            "openalex": [],
            "type": {"article", "preprint"},
        }
    )
    assert (
        last_params(httpx_mock)["filter"]
        == "publication_year:2024,type:article|preprint"
    )


async def test_widened_and_2026_filters_serialize(client, httpx_mock):
    httpx_mock.add_response(json=envelope([]))
    filters = WorksFilters(
        publication_year="2020-2024",
        cited_by_count=">100",
        best_open_version="published",
        is_pulled=True,
        pull_notice_works_link_type="retraction",
        awards_funder_id=["F1", "F2"],
        fwci=">1.5",
        pmcid="PMC12345",
        indexed_in=["crossref", "pubmed"],
    )
    await client.works.search(filters)
    parts = set(last_params(httpx_mock)["filter"].split(","))
    assert parts == {
        "publication_year:2020-2024",
        "cited_by_count:>100",
        "best_open_version:published",
        "is_pulled:true",
        "pull_notice_works.link_type:retraction",
        "awards.funder_id:F1|F2",
        "fwci:>1.5",
        "pmcid:PMC12345",
        "indexed_in:crossref|pubmed",
    }

    httpx_mock.add_response(json=envelope([]))
    await client.locations.search(LocationsFilters(provenance="crossref", is_oa=True))
    assert last_params(httpx_mock)["filter"] == "provenance:crossref,is_oa:true"

    httpx_mock.add_response(json=envelope([]))
    await client.links.search(LinksFilters(origin="W1", link_type="citation"))
    assert last_params(httpx_mock)["filter"] == "origin:W1,link_type:citation"


async def test_more_than_100_or_values_rejected(client, httpx_mock):
    with pytest.raises(ConfigurationError):
        await client.works.search({"openalex": [f"W{i}" for i in range(101)]})


async def test_sort_sequence_is_comma_joined(client, httpx_mock):
    httpx_mock.add_response(json=envelope([]))
    await client.works.search(sort=["display_name:asc", "cited_by_count:desc"])
    assert last_params(httpx_mock)["sort"] == "display_name:asc,cited_by_count:desc"


async def test_iterate_pages_with_cursor_at_100_per_page(client, httpx_mock):
    httpx_mock.add_response(json=envelope([entity("W1")], next_cursor="I1"))
    httpx_mock.add_response(json=envelope([entity("W2")]))
    collected = [work async for work in client.works.iterate()]
    assert [work.id for work in collected] == [
        "https://openalex.org/W1",
        "https://openalex.org/W2",
    ]
    requests = httpx_mock.get_requests()
    assert dict(requests[0].url.params)["cursor"] == "*"
    assert dict(requests[0].url.params)["per_page"] == "100"
    assert dict(requests[1].url.params)["cursor"] == "I1"


async def test_iterate_respects_limit_and_on_page(client, httpx_mock):
    httpx_mock.add_response(
        json=envelope([entity("W1"), entity("W2")], next_cursor="I1"),
    )
    checkpoints = []
    collected = [
        work
        async for work in client.works.iterate(
            limit=1, on_page=lambda n, c: checkpoints.append((n, c))
        )
    ]
    assert len(collected) == 1
    assert checkpoints == [(1, "I1")]
    assert len(httpx_mock.get_requests()) == 1


async def test_count_requests_minimal_payload(client, httpx_mock):
    httpx_mock.add_response(json=envelope([], count=42))
    assert await client.works.count() == 42
    params = last_params(httpx_mock)
    assert params["per_page"] == "1"
    assert params["select"] == "id"
    assert params["page"] == "1"
    assert "cursor" not in params


async def test_corpus_and_include_flags_stay_out_of_filter(client, httpx_mock):
    httpx_mock.add_response(json=envelope([]))
    await client.works.search(
        None, corpus="expansion", include_parts=True, include_pulled=False
    )
    params = last_params(httpx_mock)
    assert params["corpus"] == "expansion"
    assert params["include_parts"] == "true"
    assert params["include_pulled"] == "false"
    assert "filter" not in params


async def test_invalid_corpus_rejected(client, httpx_mock):
    with pytest.raises(ConfigurationError):
        await client.works.search(None, corpus="bogus")


async def test_sample_sends_sample_and_seed(client, httpx_mock):
    httpx_mock.add_response(json=envelope([]))
    await client.works.sample(
        50, seed=42, cursor="*", corpus="all", include_parts=True, include_pulled=False
    )
    params = last_params(httpx_mock)
    assert params["sample"] == "50"
    assert params["seed"] == "42"
    assert params["cursor"] == "*"
    assert params["corpus"] == "all"
    assert params["include_parts"] == "true"
    assert params["include_pulled"] == "false"


async def test_sample_rejects_out_of_range(client, httpx_mock):
    with pytest.raises(ConfigurationError):
        await client.works.sample(0)


async def test_scoped_search_uses_search_dot_param(client, httpx_mock):
    httpx_mock.add_response(json=envelope([]))
    await client.works.search_scoped(
        "photosynthesis",
        scope="title_abstract_keywords",
        cursor="*",
        corpus="expansion",
        rerank=True,
    )
    params = last_params(httpx_mock)
    assert params["search.title_abstract_keywords"] == "photosynthesis"
    assert params["cursor"] == "*"
    assert params["corpus"] == "expansion"
    assert params["rerank"] == "true"


async def test_autocomplete_filters_and_entity_validation(client, httpx_mock):
    httpx_mock.add_response(json={"results": []})
    await client.autocomplete(
        "einstein", entity_type="authors", filters={"has_orcid": True}
    )
    params = last_params(httpx_mock)
    assert params["q"] == "einstein"
    assert params["filter"] == "has_orcid:true"

    with pytest.raises(ConfigurationError, match="entity_type"):
        await client.autocomplete("grant", entity_type="awards")


async def test_client_request_forwards_data_content_timeout(client, httpx_mock):
    httpx_mock.add_response(json={"ok": True})
    response = await client.request("POST", "works", content=b"payload", timeout=12.0)
    assert response.json() == {"ok": True}
    request = httpx_mock.get_requests()[-1]
    assert request.content == b"payload"


async def test_client_request_forwards_follow_redirects(client, httpx_mock):
    redirect = {
        "status_code": 301,
        "headers": {"Location": f"{BASE_URL}/works/W2"},
    }
    httpx_mock.add_response(json=entity("W1"), **redirect)
    httpx_mock.add_response(json=entity("W1"), **redirect)
    httpx_mock.add_response(json=entity("W2"))

    # Default: the 3xx response comes back untouched.
    stopped = await client.request("GET", "works/W1")
    assert stopped.status_code == 301
    assert len(httpx_mock.get_requests()) == 1

    # `follow_redirects=True` is forwarded to httpx for this request only.
    followed = await client.request("GET", "works/W1", follow_redirects=True)
    assert followed.status_code == 200
    assert followed.json() == entity("W2")
    assert httpx_mock.get_requests()[2].url.path == "/works/W2"
    assert len(httpx_mock.get_requests()) == 3


async def test_client_request_forwards_retry_policy(settings, httpx_mock):
    retrying_client = OpenAlexClient(
        settings=settings.model_copy(update={"max_retries": 1})
    )
    async with retrying_client:
        httpx_mock.add_response(status_code=500, json={})
        with pytest.raises(APIError):
            await retrying_client.request("GET", "works", retry=False)
        assert len(httpx_mock.get_requests()) == 1

        httpx_mock.add_response(status_code=500, json={})
        with pytest.raises(APIError):
            await retrying_client.request("POST", "works")
        assert len(httpx_mock.get_requests()) == 2

        httpx_mock.add_response(status_code=500, json={}, headers={"Retry-After": "0"})
        httpx_mock.add_response(json={"ok": True})
        response = await retrying_client.request("POST", "works", retry=True)
        assert response.json() == {"ok": True}
        assert len(httpx_mock.get_requests()) == 4


async def test_on_response_captures_rate_limit_headers(client, httpx_mock):
    assert client.last_rate_limit_headers == {}
    httpx_mock.add_response(
        json=entity("W1"),
        headers={
            "X-RateLimit-Limit": "100",
            "X-RateLimit-Remaining": "99",
            "X-RateLimit-Credits-Remaining": "1000",
            "X-Other-Header": "ignored",
        },
    )
    await client.works.get("W1")
    captured = client.last_rate_limit_headers
    assert captured == {
        "x-ratelimit-limit": "100",
        "x-ratelimit-remaining": "99",
        "x-ratelimit-credits-remaining": "1000",
    }
    captured["x-ratelimit-remaining"] = "mutated"
    assert client.last_rate_limit_headers["x-ratelimit-remaining"] == "99"

    httpx_mock.add_response(
        status_code=429,
        json={"reason": "daily_budget"},
        headers={"X-RateLimit-Remaining": "0"},
    )
    with pytest.raises(RateLimitError):
        await client.works.search()
    assert client.last_rate_limit_headers == {"x-ratelimit-remaining": "0"}

    # The exhausted response carried no reset header, so the quota hook
    # refuses further sends instead of guessing a wait.
    with pytest.raises(QuotaExhaustedError, match="reset time"):
        await client.works.get("W2")
    assert client.last_rate_limit_headers == {"x-ratelimit-remaining": "0"}


async def test_group_by_sends_group_by_param(client, httpx_mock):
    buckets = load_fixture("group_by.json")["group_by"]
    httpx_mock.add_response(
        json={
            "group_by": buckets,
            "meta": {"count": 2, "groups_count": 2, "next_cursor": "C1"},
        }
    )
    page = await client.works.group_by("type")
    assert isinstance(page, Page)
    assert page.results[0].key == buckets[0]["key"]
    assert page.total == 2
    assert page.next_cursor == "C1"
    assert page.meta["groups_count"] == 2
    assert last_params(httpx_mock)["group_by"] == "type"


async def test_group_by_and_sample_on_entity_resources(client, httpx_mock):
    buckets = load_fixture("group_by.json")["group_by"]
    httpx_mock.add_response(
        json={"group_by": buckets, "meta": {"count": 2, "groups_count": 2}}
    )
    author_groups = await client.authors.group_by(
        "last_known_institutions.country_code"
    )
    assert isinstance(author_groups, Page)
    assert httpx_mock.get_requests()[-1].url.path == "/authors"
    assert last_params(httpx_mock)["group_by"] == "last_known_institutions.country_code"

    httpx_mock.add_response(json=envelope([entity("S1")], count=5))
    source_sample = await client.sources.sample(5, seed=7, select=["id"])
    assert source_sample.results[0].id == "https://openalex.org/S1"
    assert httpx_mock.get_requests()[-1].url.path == "/sources"
    assert last_params(httpx_mock)["sample"] == "5"
    assert last_params(httpx_mock)["seed"] == "7"


async def test_iterate_group_by_cursor_and_limit(client, httpx_mock):
    buckets = load_fixture("group_by.json")["group_by"]
    httpx_mock.add_response(
        json={
            "group_by": [buckets[0]],
            "meta": {"count": 2, "groups_count": 2, "next_cursor": "G2"},
        }
    )
    httpx_mock.add_response(
        json={
            "group_by": [buckets[1]],
            "meta": {"count": 2, "groups_count": 2, "next_cursor": None},
        }
    )
    collected = [
        bucket
        async for bucket in client.institutions.iterate_group_by(
            "country_code", filters={"is_global_south": True}
        )
    ]
    assert [b.key for b in collected] == ["2021", "2022"]
    requests = httpx_mock.get_requests()
    assert requests[0].url.path == "/institutions"
    assert dict(requests[0].url.params)["cursor"] == "*"
    assert dict(requests[0].url.params)["group_by"] == "country_code"
    assert dict(requests[0].url.params)["filter"] == "is_global_south:true"
    assert dict(requests[1].url.params)["cursor"] == "G2"

    httpx_mock.add_response(
        json={
            "group_by": buckets,
            "meta": {"count": 2, "groups_count": 2, "next_cursor": "G2"},
        }
    )
    limited = [
        bucket async for bucket in client.works.iterate_group_by("type", limit=1)
    ]
    assert len(limited) == 1
    assert len(httpx_mock.get_requests()) == 3

    zero_limited = [
        bucket async for bucket in client.works.iterate_group_by("type", limit=0)
    ]
    assert zero_limited == []
    assert len(httpx_mock.get_requests()) == 3

    with pytest.raises(ConfigurationError, match="non-negative"):
        client.works.iterate_group_by("type", limit=-1)


def test_bogus_filters_removed_and_ranges_supported():
    assert "best_oa_version" not in WorksFilters.model_fields
    assert "best_open_version" in WorksFilters.model_fields

    for model_cls in (SourcesFilters, InstitutionsFilters):
        assert "works_count_range" not in model_cls.model_fields
        assert "cited_by_count_range" not in model_cls.model_fields
        assert "works_count" in model_cls.model_fields
        assert "cited_by_count" in model_cls.model_fields

    for model_cls in (
        TopicsFilters,
        KeywordsFilters,
        PublishersFilters,
        FundersFilters,
    ):
        assert "works_count_range" not in model_cls.model_fields
        assert "works_count" in model_cls.model_fields

    sources_filter = SourcesFilters(works_count=">1000", cited_by_count="100-500")
    dumped = sources_filter.model_dump(exclude_none=True, by_alias=True)
    assert dumped == {"works_count": ">1000", "cited_by_count": "100-500"}


async def test_batch_get_splits_at_100_and_keys_results(client, httpx_mock):
    ids = [f"W{i}" for i in range(103)]
    chunk1 = [entity(f"W{i}") for i in range(100)]
    chunk2 = [entity(f"W{i}") for i in range(100, 103)]
    httpx_mock.add_response(json=envelope(chunk1, count=100))
    httpx_mock.add_response(json=envelope(chunk2, count=3))
    result = await client.works.batch_get(ids, field="openalex")
    assert len(result) == 103
    assert "W1" in result and "W102" in result
    requests = httpx_mock.get_requests()
    assert dict(requests[0].url.params)["filter"] == "openalex:" + "|".join(
        f"W{i}" for i in range(100)
    )
    assert dict(requests[0].url.params)["per_page"] == "100"
    assert dict(requests[1].url.params)["filter"] == "openalex:W100|W101|W102"
    assert dict(requests[1].url.params)["per_page"] == "3"


async def test_batch_get_default_field_uses_openalex_filter(client, httpx_mock):
    # OpenAlex has no `id` filter; `filter=id:...` returns 400.
    httpx_mock.add_response(json=envelope([entity("W1")], count=1))
    result = await client.works.batch_get(["https://openalex.org/W1"])
    assert "W1" in result
    assert last_params(httpx_mock)["filter"] == "openalex:W1"


async def test_batch_get_external_ids_key_properly(client, httpx_mock):
    httpx_mock.add_response(
        json=envelope(
            [
                {
                    "id": "https://openalex.org/A1",
                    "orcid": "https://orcid.org/0000-0001-6187-6610",
                }
            ],
            count=1,
        )
    )
    authors = await client.authors.batch_get(["0000-0001-6187-6610"], field="orcid")
    assert "0000-0001-6187-6610" in authors

    httpx_mock.add_response(
        json=envelope(
            [
                {
                    "id": "https://openalex.org/I1",
                    "ror": "https://ror.org/02nr0ka47",
                }
            ],
            count=1,
        )
    )
    insts = await client.institutions.batch_get(
        ["https://ror.org/02nr0ka47"], field="ror"
    )
    assert "02nr0ka47" in insts

    httpx_mock.add_response(
        json=envelope(
            [
                {
                    "id": "https://openalex.org/S1",
                    "issn": ["0028-0836", "1476-4687"],
                }
            ],
            count=1,
        )
    )
    sources = await client.sources.batch_get(["0028-0836"], field="issn")
    assert "0028-0836" in sources

    httpx_mock.add_response(
        json=envelope(
            [
                {
                    "id": "https://openalex.org/W1",
                    "ids": {
                        "openalex": "https://openalex.org/W1",
                        "pmid": "https://pubmed.ncbi.nlm.nih.gov/29456894",
                        "pmcid": "https://www.ncbi.nlm.nih.gov/pmc/articles/PMC1234567",
                    },
                }
            ],
            count=1,
        )
    )
    by_pmid = await client.works.batch_get(["29456894"], field="pmid")
    assert "29456894" in by_pmid

    httpx_mock.add_response(
        json=envelope(
            [
                {
                    "id": "https://openalex.org/W1",
                    "ids": {
                        "openalex": "https://openalex.org/W1",
                        "pmcid": "https://www.ncbi.nlm.nih.gov/pmc/articles/PMC1234567",
                    },
                }
            ],
            count=1,
        )
    )
    by_pmcid = await client.works.batch_get(["PMC1234567"], field="pmcid")
    assert "PMC1234567" in by_pmcid


async def test_batch_get_by_doi_normalizes_keys(client, httpx_mock):
    records = [
        {"id": "https://openalex.org/W1", "doi": "https://doi.org/10.1234/abc"},
        {"id": "https://openalex.org/W2", "doi": "10.5678/def"},
    ]
    httpx_mock.add_response(json=envelope(records, count=2))
    result = await client.works.batch_get_by_doi(
        ["https://doi.org/10.1234/ABC", "10.5678/DEF"]
    )
    assert sorted(result) == ["10.1234/abc", "10.5678/def"]
    params = last_params(httpx_mock)
    assert params["filter"] == "doi:10.1234/abc|10.5678/def"


async def test_citing_rejects_a_caller_cites_filter(client, httpx_mock):
    """citing() derives ``cites`` from work_id; a caller cites filter raises."""
    for filters in ({"cites": "W_IGNORED"}, WorksFilters(cites="W_IGNORED")):
        with pytest.raises(ConfigurationError, match="not both"):
            await client.works.citing("W2741809807", limit=5, filters=filters)
    assert httpx_mock.get_requests() == []


async def test_citing_merges_other_filters_with_cites(client, httpx_mock):
    httpx_mock.add_response(json=envelope([entity("W9")]))
    citing = await client.works.citing(
        "W2741809807",
        limit=5,
        filters={"is_oa": True, "language": None},
    )
    assert len(citing) == 1
    params = last_params(httpx_mock)
    assert set(params["filter"].split(",")) == {"cites:W2741809807", "is_oa:true"}
    assert params["cursor"] == "*"


async def test_referenced_works_fetches_targets(client, httpx_mock):
    httpx_mock.add_response(
        json={**WORK, "referenced_works": [WORK["id"], "https://openalex.org/W999"]},
    )
    httpx_mock.add_response(
        json=envelope([{"id": WORK["id"], "display_name": WORK["title"]}], count=1),
    )
    referenced = await client.works.referenced("W2741809807", limit=10)
    assert referenced[0].id == WORK["id"]
    params = last_params(httpx_mock)
    assert params["filter"] == "openalex:W2741809807|W999"

    with pytest.raises(ConfigurationError, match="positive"):
        await client.works.referenced("W2741809807", limit=0)
    with pytest.raises(ConfigurationError, match="positive"):
        await client.works.referenced("W2741809807", limit=-1)


async def test_other_resources_use_their_paths(client, httpx_mock):
    for name, path in [
        ("authors", "authors"),
        ("sources", "sources"),
        ("institutions", "institutions"),
        ("topics", "topics"),
        ("keywords", "keywords"),
        ("publishers", "publishers"),
        ("funders", "funders"),
        ("awards", "awards"),
    ]:
        httpx_mock.add_response(json=envelope([]))
        page = await getattr(client, name).search()
        assert httpx_mock.get_requests()[-1].url.path == f"/{path}"
        assert page.results == []


async def test_sample_takes_sample_size_keyword_with_default(client, httpx_mock):
    httpx_mock.add_response(json=envelope([]))
    await client.works.sample(sample_size=25, seed=3)
    params = last_params(httpx_mock)
    assert params["sample"] == "25"
    assert params["seed"] == "3"
    httpx_mock.add_response(json=envelope([]))
    await client.works.sample()
    assert last_params(httpx_mock)["sample"] == "100"


async def test_search_scoped_takes_query_keyword(client, httpx_mock):
    httpx_mock.add_response(json=envelope([]))
    await client.works.search_scoped("coral reefs", scope="exact")
    assert last_params(httpx_mock)["search.exact"] == "coral reefs"


async def test_citing_forwards_select_and_page_size(client, httpx_mock):
    httpx_mock.add_response(json=envelope([entity("W9")], count=1))
    await client.works.citing(
        "W2741809807",
        limit=5,
        select=["id", "title"],
        page_size=50,
        sort="publication_date:desc",
    )
    params = last_params(httpx_mock)
    assert set(params["filter"].split(",")) == {"cites:W2741809807"}
    assert params["select"] == "id,title"
    assert params["per_page"] == "50"
    assert params["sort"] == "publication_date:desc"
