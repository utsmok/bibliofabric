"""Outgoing request shape: paths, params, filters, paging, and guards."""

import pytest

from bibliofabric import ConfigurationError, NotFoundError
from bibliofabric.clinicaltrials import ClinicalTrialsSettings, StudyFilters

from ..conftest import envelope, load_fixture, study

STUDY = load_fixture("study.json")
NCT_ID = STUDY["protocolSection"]["identificationModule"]["nctId"]


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


def last_params(httpx_mock) -> dict[str, str]:
    return dict(last_request(httpx_mock).url.params)


async def test_get_uses_nct_id_and_accepts_json(client, httpx_mock):
    httpx_mock.add_response(json=STUDY)
    record = await client.studies.get(NCT_ID)
    assert record.protocol_section.identification_module.nct_id == NCT_ID
    request = last_request(httpx_mock)
    assert request.url.path == "/api/v2/studies/NCT03856515"
    assert request.headers["accept"] == "application/json"


async def test_get_normalizes_id_forms(client, httpx_mock):
    httpx_mock.add_response(json=STUDY)
    await client.studies.get("https://clinicaltrials.gov/study/nct00841061")
    assert last_request(httpx_mock).url.path == "/api/v2/studies/NCT00841061"


async def test_get_rejects_non_nct_ids(client):
    with pytest.raises(ConfigurationError):
        await client.studies.get("metadata")


async def test_get_raises_not_found(client, httpx_mock):
    httpx_mock.add_response(text="NCT number NCT99999999 not found", status_code=404)
    with pytest.raises(NotFoundError):
        await client.studies.get("NCT99999999")


async def test_search_omits_page_token_on_first_page(client, httpx_mock):
    httpx_mock.add_response(json=envelope([study()], total_count=613955))
    page = await client.studies.search(page_size=25)
    assert page.total == 613955
    params = last_params(httpx_mock)
    assert "pageToken" not in params
    assert params["pageSize"] == "25"
    assert params["countTotal"] == "true"


async def test_search_carries_cursor_on_continuation(client, httpx_mock):
    httpx_mock.add_response(json=envelope([study()], next_page_token="tok1"))
    await client.studies.search(cursor="tok1", query="cancer")
    params = last_params(httpx_mock)
    assert params["pageToken"] == "tok1"
    assert params["query.term"] == "cancer"


async def test_search_clamps_page_size(client, httpx_mock):
    httpx_mock.add_response(json=envelope([study()]))
    await client.studies.search(page_size=5000)
    assert last_params(httpx_mock)["pageSize"] == "1000"


async def test_search_maps_query_to_query_term(client, httpx_mock):
    httpx_mock.add_response(json=envelope([study()]))
    await client.studies.search(query="AREA[LastUpdatePostDate]RANGE[2023-01-15,MAX]")
    assert last_params(httpx_mock)["query.term"] == (
        "AREA[LastUpdatePostDate]RANGE[2023-01-15,MAX]"
    )


async def test_search_sends_filter_model_aliases(client, httpx_mock):
    httpx_mock.add_response(json=envelope([study()]))
    filters = StudyFilters(
        query_cond="lung cancer",
        filter_advanced="AREA[StudyType]INTERVENTIONAL",
        post_filter_overall_status="RECRUITING",
    )
    await client.studies.search(filters)
    params = last_params(httpx_mock)
    assert params["query.cond"] == "lung cancer"
    assert params["filter.advanced"] == "AREA[StudyType]INTERVENTIONAL"
    assert params["postFilter.overallStatus"] == "RECRUITING"


async def test_search_joins_sequence_filters_with_commas(client, httpx_mock):
    httpx_mock.add_response(json=envelope([study()]))
    await client.studies.search(StudyFilters(filter_ids=["NCT00841061", "NCT04000165"]))
    assert last_params(httpx_mock)["filter.ids"] == "NCT00841061,NCT04000165"


async def test_search_sends_sort_and_fields(client, httpx_mock):
    httpx_mock.add_response(json=envelope([study()]))
    await client.studies.search(
        sort="LastUpdatePostDate:desc", select=["NCTId", "BriefTitle"]
    )
    params = last_params(httpx_mock)
    assert params["sort"] == "LastUpdatePostDate:desc"
    assert params["fields"] == "NCTId,BriefTitle"


async def test_get_select_maps_to_fields(client, httpx_mock):
    httpx_mock.add_response(json=STUDY)
    await client.studies.get(NCT_ID, select=["NCTId", "BriefTitle"])
    assert last_params(httpx_mock)["fields"] == "NCTId,BriefTitle"


async def test_iterate_walks_pages_until_token_ends(client, httpx_mock):
    httpx_mock.add_response(
        json=envelope([study("NCT00841061")], next_page_token="tok1")
    )
    httpx_mock.add_response(
        json=envelope([study("NCT04000165")], next_page_token="tok2")
    )
    httpx_mock.add_response(json=envelope([study("NCT00587795")]))
    records = [record async for record in client.studies.iterate(page_size=500)]
    assert [r.protocol_section.identification_module.nct_id for r in records] == [
        "NCT00841061",
        "NCT04000165",
        "NCT00587795",
    ]
    requests = httpx_mock.get_requests()
    assert "pageToken" not in dict(requests[0].url.params)
    assert dict(requests[1].url.params)["pageToken"] == "tok1"
    assert dict(requests[2].url.params)["pageToken"] == "tok2"


async def test_batch_get_sends_pipe_joined_filter_ids(client, httpx_mock):
    httpx_mock.add_response(json=envelope([study("NCT00841061"), study("NCT04000165")]))
    result = await client.studies.batch_get(["nct00841061", "NCT04000165"])
    params = last_params(httpx_mock)
    assert params["filter.ids"] == "NCT00841061|NCT04000165"
    assert params["pageSize"] == "2"
    assert sorted(result) == ["NCT00841061", "NCT04000165"]


async def test_batch_get_chunks_past_the_8k_query_cap(client, httpx_mock):
    """600 ids split so every ``filter.ids`` query stays far below 8 KB."""
    ids = [f"NCT{i + 1:08d}" for i in range(600)]
    # Chunks run concurrently, so every answer carries every study.
    for _ in range(2):
        httpx_mock.add_response(json=envelope([study(nct_id) for nct_id in ids]))
    result = await client.studies.batch_get(ids)
    assert sorted(result) == ids
    chunks = [
        dict(request.url.params)["filter.ids"].split("|")
        for request in httpx_mock.get_requests()
    ]
    assert sorted(chunks) == [ids[:500], ids[500:]]
    assert all(len("|".join(chunk)) < 6_000 for chunk in chunks)


async def test_metadata_requests_route(client, httpx_mock):
    nodes = load_fixture("metadata.json")
    httpx_mock.add_response(json=nodes)
    fields = await client.studies.metadata(include_indexed_only=True)
    assert fields[0].name
    params = last_params(httpx_mock)
    assert params["includeIndexedOnly"] == "true"
    assert "includeHistoricOnly" not in params


async def test_search_areas_and_enums(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("search_areas.json"))
    documents = await client.studies.search_areas()
    assert documents[0].name == "Study"
    httpx_mock.add_response(json=load_fixture("enums.json"))
    infos = await client.studies.enums()
    assert all(info.type for info in infos)
    assert last_request(httpx_mock).url.path == "/api/v2/studies/enums"


async def test_version(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("version.json"))
    version = await client.version()
    assert version.api_version == "2.0.5"
    assert last_request(httpx_mock).url.path == "/api/v2/version"


async def test_stats_routes(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("stats_size.json"))
    sizes = await client.stats.sizes()
    assert sizes.total_studies > 0
    httpx_mock.add_response(json=load_fixture("stats_field_values.json"))
    values = await client.stats.field_values(fields=["Phase"], types=["ENUM"])
    params = last_params(httpx_mock)
    assert params["fields"] == "Phase"
    assert params["types"] == "ENUM"
    assert values[0].top_values
    httpx_mock.add_response(json=load_fixture("stats_field_sizes.json"))
    field_sizes = await client.stats.field_sizes(fields=["Phase"])
    assert field_sizes[0].max_size == 2


async def test_stats_rejects_unknown_field_types(client):
    with pytest.raises(ConfigurationError):
        await client.stats.field_values(types=["WIDGET"])


async def test_download_csv_walks_page_tokens(client, httpx_mock, tmp_path):
    httpx_mock.add_response(
        text="NCT Number\nNCT00841061\n",
        headers={"x-next-page-token": "tok1"},
    )
    httpx_mock.add_response(text="NCT04000165\n")
    dest = tmp_path / "result.csv"
    result = await client.studies.download_csv(dest, query="cancer", page_size=100)
    assert result == dest
    assert "NCT00841061" in dest.read_text()
    assert "NCT04000165" in dest.read_text()
    requests = httpx_mock.get_requests()
    first, second = dict(requests[0].url.params), dict(requests[1].url.params)
    assert first["format"] == "csv"
    assert "pageToken" not in first
    assert second["pageToken"] == "tok1"
    assert second["pageSize"] == "100"
    assert "countTotal" not in first


async def test_download_csv_rejects_bad_page_size(client, tmp_path):
    with pytest.raises(ConfigurationError):
        await client.studies.download_csv(tmp_path / "x.csv", page_size=0)


async def test_count_uses_minimal_page(client, httpx_mock):
    httpx_mock.add_response(json=envelope([], total_count=613955))
    total = await client.studies.count(query="cancer")
    assert total == 613955
    params = last_params(httpx_mock)
    assert params["pageSize"] == "1"
    assert params["countTotal"] == "true"
    assert "pageToken" not in params


async def test_client_settings_defaults():
    explicit = ClinicalTrialsSettings(_env_file=None)
    assert explicit.max_requests_per_second == 0.5
    assert explicit.max_concurrency == 2


async def test_client_uses_default_base_url(client, httpx_mock):
    httpx_mock.add_response(json=STUDY)
    await client.studies.get(NCT_ID)
    assert last_request(httpx_mock).url.host == "clinicaltrials.gov"


async def test_search_routes_nct_id_query_with_filters_to_filter_ids(
    client, httpx_mock
):
    httpx_mock.add_response(json=envelope([]))
    await client.studies.search(
        query="nct04280705",
        filters={"filter.overallStatus": "RECRUITING"},
    )
    params = last_params(httpx_mock)
    assert "query.term" not in params
    assert params["filter.ids"] == "NCT04280705"
    assert params["filter.overallStatus"] == "RECRUITING"


@pytest.mark.parametrize(
    "query",
    [
        "NCT00841061 NCT04000165",
        "nct00841061, NCT04000165",
        "NCT00841061|nct04000165",
        "NCT00841061 OR NCT04000165",
        "nct00841061 or nct04000165",
    ],
)
async def test_search_routes_multi_nct_id_queries_with_filters(
    client, httpx_mock, query
):
    httpx_mock.add_response(json=envelope([]))
    await client.studies.search(
        query=query,
        filters=StudyFilters(filter_overall_status="RECRUITING"),
    )
    params = last_params(httpx_mock)
    assert "query.term" not in params
    assert params["filter.ids"] == "NCT00841061,NCT04000165"
    assert params["filter.overallStatus"] == "RECRUITING"


async def test_search_keeps_unfiltered_nct_id_query_in_query_term(client, httpx_mock):
    httpx_mock.add_response(json=envelope([study()]))
    await client.studies.search(query="NCT04280705")
    params = last_params(httpx_mock)
    assert params["query.term"] == "NCT04280705"
    assert "filter.ids" not in params


async def test_search_routes_study_filters_query_id_with_filters(client, httpx_mock):
    httpx_mock.add_response(json=envelope([]))
    await client.studies.search(
        StudyFilters(
            query_id="nct04280705",
            post_filter_overall_status="RECRUITING",
        )
    )
    params = last_params(httpx_mock)
    assert "query.id" not in params
    assert params["filter.ids"] == "NCT04280705"
    assert params["postFilter.overallStatus"] == "RECRUITING"


async def test_search_routes_nct_id_query_with_agg_filters(client, httpx_mock):
    httpx_mock.add_response(json=envelope([]))
    await client.studies.search(
        query="NCT04280705",
        filters=StudyFilters(agg_filters="status:rec"),
    )
    params = last_params(httpx_mock)
    assert "query.term" not in params
    assert params["filter.ids"] == "NCT04280705"
    assert params["aggFilters"] == "status:rec"


async def test_search_intersects_routed_nct_ids_with_existing_filter_ids(
    client, httpx_mock
):
    httpx_mock.add_response(json=envelope([]))
    await client.studies.search(
        query="NCT00841061, NCT04000165",
        filters=StudyFilters(
            filter_ids=["nct04000165", "NCT00587795"],
            filter_overall_status="RECRUITING",
        ),
    )
    params = last_params(httpx_mock)
    assert "query.term" not in params
    assert params["filter.ids"] == "NCT04000165"
    assert params["filter.overallStatus"] == "RECRUITING"


async def test_search_rejects_disjoint_nct_ids_between_query_and_filter_ids(client):
    with pytest.raises(ConfigurationError, match="no ids in common"):
        await client.studies.search(
            query="NCT00841061",
            filters=StudyFilters(
                filter_ids=["NCT04000165"],
                filter_overall_status="RECRUITING",
            ),
        )


@pytest.mark.parametrize(
    "query",
    [
        "cancer NCT04280705",
        "NCT04280705 AND NCT00841061",
        "AREA[NCTId]NCT04280705",
    ],
)
async def test_search_preserves_mixed_text_and_essie_queries_with_filters(
    client, httpx_mock, query
):
    httpx_mock.add_response(json=envelope([study()]))
    await client.studies.search(
        query=query,
        filters=StudyFilters(filter_overall_status="RECRUITING"),
    )
    params = last_params(httpx_mock)
    assert params["query.term"] == query
    assert "filter.ids" not in params


async def test_search_preserves_nct_query_when_another_query_param_is_text(
    client, httpx_mock
):
    httpx_mock.add_response(json=envelope([study()]))
    await client.studies.search(
        query="NCT04280705",
        filters=StudyFilters(
            query_cond="lung cancer",
            filter_overall_status="RECRUITING",
        ),
    )
    params = last_params(httpx_mock)
    assert params["query.term"] == "NCT04280705"
    assert params["query.cond"] == "lung cancer"
    assert "filter.ids" not in params


async def test_download_csv_routes_nct_id_query_with_filters(
    client, httpx_mock, tmp_path
):
    httpx_mock.add_response(text="NCT Number\n")
    dest = tmp_path / "filtered.csv"
    await client.studies.download_csv(
        dest,
        query="nct04280705",
        filters=StudyFilters(filter_overall_status="RECRUITING"),
    )
    params = last_params(httpx_mock)
    assert params["format"] == "csv"
    assert "query.term" not in params
    assert params["filter.ids"] == "NCT04280705"
    assert params["filter.overallStatus"] == "RECRUITING"
