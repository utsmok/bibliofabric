"""Outgoing request shape: bracketed parameter names, paging, filters, routes."""

import pytest

from bibliofabric.exceptions import ConfigurationError
from bibliofabric.osfpreprints import PreprintFilters, ProviderFilters

from ..conftest import envelope, load_fixture, preprint_record


async def test_search_sends_numbered_page_params(client, httpx_mock):
    httpx_mock.add_response(json=envelope([]))
    await client.preprints.search(page_size=25)
    params = dict(httpx_mock.get_requests()[0].url.params)
    assert params == {"page": "1", "page[size]": "25"}


async def test_search_page_size_clamps_to_the_upstream_cap(client, httpx_mock):
    httpx_mock.add_response(json=envelope([]))
    await client.preprints.search(page_size=500)
    assert dict(httpx_mock.get_requests()[0].url.params)["page[size]"] == "100"


async def test_provider_list_uses_the_wide_page_size(client, httpx_mock):
    httpx_mock.add_response(json=envelope([]))
    await client.providers.search()
    params = dict(httpx_mock.get_requests()[0].url.params)
    assert params == {"page": "1", "page[size]": "1000"}


async def test_model_filters_travel_as_bracketed_params(client, httpx_mock):
    httpx_mock.add_response(json=envelope([]))
    await client.preprints.search(
        PreprintFilters(
            title="CRISPR",
            is_published=True,
            provider="osf",
            date_created_gte="2025-01-01",
        ),
        sort="-date_created",
    )
    params = dict(httpx_mock.get_requests()[0].url.params)
    assert params["filter[title]"] == "CRISPR"
    assert params["filter[is_published]"] == "true"
    assert params["filter[provider]"] == "osf"
    assert params["filter[date_created][gte]"] == "2025-01-01"
    assert params["sort"] == "-date_created"


async def test_mapping_filters_keep_the_bracket_keys(client, httpx_mock):
    httpx_mock.add_response(json=envelope([]))
    await client.preprints.search({"filter[tags]": "reproducibility"})
    assert (
        dict(httpx_mock.get_requests()[0].url.params)["filter[tags]"]
        == "reproducibility"
    )


async def test_unknown_sort_is_rejected_before_sending(client):
    with pytest.raises(ConfigurationError, match="sort must be one of"):
        await client.preprints.search(sort="title")


async def test_sequence_filter_values_join_with_commas(client, httpx_mock):
    httpx_mock.add_response(json=envelope([]))
    await client.providers.search(ProviderFilters(name=["osf", "psyarxiv"]))
    assert (
        dict(httpx_mock.get_requests()[0].url.params)["filter[name]"] == "osf,psyarxiv"
    )


async def test_count_reads_the_total_from_links_meta(client, httpx_mock):
    httpx_mock.add_response(json=envelope([], total=207068))
    assert await client.preprints.count() == 207068
    params = dict(httpx_mock.get_requests()[0].url.params)
    assert params["page[size]"] == "1"


async def test_provider_preprints_route_and_params(client, httpx_mock):
    httpx_mock.add_response(json=envelope([preprint_record()], total=1))
    page = await client.providers.preprints(
        "osf", filters=PreprintFilters(provider="osf"), page=2, page_size=10
    )
    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/v2/providers/preprints/osf/preprints/"
    params = dict(request.url.params)
    assert params["page"] == "2"
    assert params["filter[provider]"] == "osf"
    assert page.results[0].id == "muryv_v2"


@pytest.mark.parametrize(
    ("call", "expected_path", "fixture"),
    [
        pytest.param(
            lambda c, pid: c.preprints.storage_files(pid),
            "/v2/preprints/muryv_v2/files/osfstorage/",
            "file",
            id="storage_files",
        ),
        pytest.param(
            lambda c, pid: c.preprints.citation(pid),
            "/v2/preprints/muryv_v2/citation/",
            "citation",
            id="citation",
        ),
        pytest.param(
            lambda c, pid: c.preprints.styled_citation(pid, "apa"),
            "/v2/preprints/muryv_v2/citation/apa/",
            "styled_citation",
            id="styled_citation",
        ),
        pytest.param(
            lambda c, pid: c.preprints.contributors(pid),
            "/v2/preprints/muryv_v2/contributors/",
            "contributor",
            id="contributors",
        ),
        pytest.param(
            lambda c, pid: c.preprints.bibliographic_contributors(pid),
            "/v2/preprints/muryv_v2/bibliographic_contributors/",
            "contributor",
            id="bibliographic_contributors",
        ),
        pytest.param(
            lambda c, pid: c.preprints.identifiers(pid),
            "/v2/preprints/muryv_v2/identifiers/",
            "identifier",
            id="identifiers",
        ),
        pytest.param(
            lambda c, pid: c.preprints.subjects(pid),
            "/v2/preprints/muryv_v2/subjects/",
            "subject",
            id="subjects",
        ),
        pytest.param(
            lambda c, pid: c.preprints.versions(pid),
            "/v2/preprints/muryv_v2/versions/",
            "preprint",
            id="versions",
        ),
        pytest.param(
            lambda c, pid: c.preprints.institutions(pid),
            "/v2/preprints/muryv_v2/institutions/",
            "institution",
            id="institutions",
        ),
        pytest.param(
            lambda c, pid: c.preprints.review_actions(pid),
            "/v2/preprints/muryv_v2/review_actions/",
            "review_action",
            id="review_actions",
        ),
        pytest.param(
            lambda c, pid: c.providers.licenses(pid),
            "/v2/providers/preprints/osf/licenses/",
            "license",
            id="licenses",
        ),
        pytest.param(
            lambda c, pid: c.providers.citation_styles(pid, default=True),
            "/v2/providers/preprints/osf/citation_styles/",
            "citation_style",
            id="citation_styles",
        ),
        pytest.param(
            lambda c, pid: c.providers.subjects(pid),
            "/v2/providers/preprints/osf/subjects/",
            "subject",
            id="provider_subjects",
        ),
        pytest.param(
            lambda c, pid: c.providers.highlighted_subjects(pid),
            "/v2/providers/preprints/osf/subjects/highlighted/",
            "subject",
            id="highlighted_subjects",
        ),
        pytest.param(
            lambda c, pid: c.providers.taxonomies(pid),
            "/v2/providers/preprints/osf/taxonomies/",
            "taxonomy",
            id="taxonomies",
        ),
        pytest.param(
            lambda c, pid: c.providers.highlighted_taxonomies(pid),
            "/v2/providers/preprints/osf/taxonomies/highlighted/",
            "taxonomy",
            id="highlighted_taxonomies",
        ),
        pytest.param(
            lambda c, pid: c.providers.moderators(pid),
            "/v2/providers/preprints/osf/moderators/",
            "review_action",
            id="moderators",
        ),
        pytest.param(
            lambda c, pid: c.providers.subscriptions(pid),
            "/v2/providers/preprints/osf/subscriptions/",
            "review_action",
            id="subscriptions",
        ),
        pytest.param(
            lambda c, pid: c.providers.withdraw_requests(pid),
            "/v2/providers/preprints/osf/withdraw_requests/",
            "review_action",
            id="withdraw_requests",
        ),
    ],
)
async def test_sub_resource_paths(client, httpx_mock, call, expected_path, fixture):
    record = load_fixture(fixture)
    single = fixture in {"citation", "styled_citation"}
    httpx_mock.add_response(json={"data": record} if single else envelope([record]))
    await call(client, "muryv_v2" if "providers" not in expected_path else "osf")
    assert httpx_mock.get_requests()[0].url.path == expected_path


async def test_citation_styles_default_flag_is_a_filter(client, httpx_mock):
    httpx_mock.add_response(json=envelope([]))
    await client.providers.citation_styles("osf", default=True)
    assert dict(httpx_mock.get_requests()[0].url.params)["filter[default]"] == "true"


async def test_embed_reaches_the_request(client, httpx_mock):
    httpx_mock.add_response(json=envelope([]))
    await client.preprints.search(params={"embed": "provider"})
    assert dict(httpx_mock.get_requests()[0].url.params)["embed"] == "provider"


async def test_blank_scoped_ids_are_rejected(client):
    with pytest.raises(ConfigurationError, match="non-empty id"):
        await client.providers.preprints("  ")


async def test_get_returns_a_validated_record(client, httpx_mock):
    httpx_mock.add_response(json={"data": load_fixture("preprint")})
    record = await client.preprints.get("muryv_v2")
    assert isinstance(record.title, str) and record.title


async def test_citation_styles_default_false_sends_false(client, httpx_mock):
    httpx_mock.add_response(json=envelope([]))
    await client.providers.citation_styles("osf", default=False)
    assert dict(httpx_mock.get_requests()[0].url.params)["filter[default]"] == "false"


async def test_preprints_batch_get_unsupported_and_empty_sort_rejected(client):
    with pytest.raises(ConfigurationError):
        await client.preprints.batch_get(["muryv_v2"])
    with pytest.raises(ConfigurationError, match="sort"):
        await client.preprints.search(sort=[])
