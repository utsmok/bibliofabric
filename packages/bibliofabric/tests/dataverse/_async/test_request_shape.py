"""Outgoing request shape: paths, params, paging, guards."""

import pytest

from bibliofabric import ConfigurationError, NotFoundError
from bibliofabric.dataverse import (
    DataverseClient,
    normalize_dataset_version,
    normalize_dataverse_alias,
    validate_metric_name,
    validate_month,
)

from ..conftest import (
    ALIAS,
    DATASET_ID,
    DATASET_PID,
    FILE_ID,
    FILE_PID,
    SMALL_ALIAS,
    dataset,
    envelope,
    file_entry,
    load_fixture,
    search_envelope,
    search_item,
    version,
)

SEARCH_PAGE = search_envelope([search_item("dataset"), search_item("file")])
DATASET_PAYLOAD = dataset()
VERSION_PAYLOAD = version()
FILES_PAGE = envelope([file_entry()])
NOT_FOUND = {"status": "ERROR", "message": "Dataset not found."}


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


def last_params(httpx_mock) -> dict[str, str]:
    return dict(last_request(httpx_mock).url.params)


async def test_search_sends_query_paging_type_and_switches(client, httpx_mock):
    httpx_mock.add_response(json=SEARCH_PAGE)
    page = await client.search.search(
        query="*",
        type=["dataset", "file"],
        subtree=SMALL_ALIAS,
        fq="publicationDate:2023",
        metadata_fields="citation:*",
        show_facets=True,
        show_entity_ids=True,
        sort="date:desc",
        page=10,
        page_size=25,
    )
    assert page.total == 2
    request = last_request(httpx_mock)
    assert request.url.path == "/api/v1/search"
    params = request.url.params
    assert params.get_list("type") == ["dataset", "file"]
    assert params.get_list("subtree") == [SMALL_ALIAS]
    assert params.get_list("fq") == ["publicationDate:2023"]
    assert params.get_list("metadata_fields") == ["citation:*"]
    assert params["q"] == "*"
    assert params["start"] == "250"
    assert params["per_page"] == "25"
    assert params["sort"] == "date"
    assert params["order"] == "desc"
    assert params["show_facets"] == "true"
    assert params["show_entity_ids"] == "true"


async def test_search_rejects_an_unknown_sort(client, httpx_mock):
    with pytest.raises(ConfigurationError):
        await client.search.search(query="*", sort="title")


async def test_search_rejects_an_unknown_type(client, httpx_mock):
    with pytest.raises(ConfigurationError):
        await client.search.search(query="*", type="grant")


async def test_search_get_is_unsupported(client):
    with pytest.raises(ConfigurationError):
        await client.search.get("46625")


async def test_count_uses_one_per_page(client, httpx_mock):
    httpx_mock.add_response(json=search_envelope([search_item()]))
    total = await client.search.count(query="*", type="dataset")
    assert total == 1
    assert last_params(httpx_mock)["per_page"] == "1"


async def test_dataverses_get_alias_owners_and_child_count(client, httpx_mock):
    payload = load_fixture("dataverse_harvard.json")
    httpx_mock.add_response(json=payload)
    got = await client.dataverses.get(ALIAS, return_owners=True)
    assert got.alias == ALIAS
    request = last_request(httpx_mock)
    assert request.url.path == f"/api/v1/dataverses/{ALIAS}"
    assert request.url.params["returnOwners"] == "true"


async def test_dataverse_url_spelling_reduces_to_the_alias(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("dataverse_harvard.json"))
    await client.dataverses.get(f"https://dataverse.harvard.edu/dataverse/{ALIAS}")
    assert last_request(httpx_mock).url.path == f"/api/v1/dataverses/{ALIAS}"


async def test_contents_and_facets(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("dataverse_small_contents.json"))
    httpx_mock.add_response(json=envelope(["subject"]))
    httpx_mock.add_response(json=load_fixture("dataverse_small_facets_details.json"))
    contents = await client.dataverses.contents(SMALL_ALIAS)
    assert contents[0].id
    facets = await client.dataverses.facets(SMALL_ALIAS)
    assert facets == ["subject"]
    details = await client.dataverses.facet_details(SMALL_ALIAS)
    assert details[0].display_name
    paths = [r.url.path for r in httpx_mock.get_requests()]
    assert paths == [
        f"/api/v1/dataverses/{SMALL_ALIAS}/contents",
        f"/api/v1/dataverses/{SMALL_ALIAS}/facets",
        f"/api/v1/dataverses/{SMALL_ALIAS}/facets",
    ]
    assert httpx_mock.get_requests()[-1].url.params["returnDetails"] == "true"


async def test_datasets_get_numeric_and_persistent_spellings(client, httpx_mock):
    httpx_mock.add_response(json=DATASET_PAYLOAD)
    httpx_mock.add_response(json=DATASET_PAYLOAD)
    got = await client.datasets.get(DATASET_ID)
    assert got.persistent_id == DATASET_PID
    await client.datasets.get(DATASET_PID, return_owners=True)
    paths = [r.url.path for r in httpx_mock.get_requests()]
    assert paths == [
        f"/api/v1/datasets/{DATASET_ID}",
        "/api/v1/datasets/:persistentId",
    ]
    second = httpx_mock.get_requests()[1]
    assert second.url.params["persistentId"] == DATASET_PID
    assert second.url.params["returnOwners"] == "true"


async def test_datasets_get_not_found_raises(client, httpx_mock):
    httpx_mock.add_response(json=NOT_FOUND, status_code=404)
    with pytest.raises(NotFoundError):
        await client.datasets.get(99999999)


async def test_version_route_builds_specifier_path(client, httpx_mock):
    httpx_mock.add_response(json=envelope(VERSION_PAYLOAD))
    got = await client.datasets.version(DATASET_PID, ":latest", exclude_files=True)
    assert got.version_state == "RELEASED"
    request = last_request(httpx_mock)
    assert request.url.path == "/api/v1/datasets/:persistentId/versions/:latest"
    assert request.url.params["persistentId"] == DATASET_PID
    assert request.url.params["excludeFiles"] == "true"


async def test_versions_list_pages_with_limit_and_offset(client, httpx_mock):
    httpx_mock.add_response(json=envelope([VERSION_PAYLOAD]))
    page = await client.datasets.versions(DATASET_ID, page=2, page_size=5)
    assert page.total is None
    request = last_request(httpx_mock)
    assert request.url.path == f"/api/v1/datasets/{DATASET_ID}/versions"
    assert request.url.params["limit"] == "5"
    assert request.url.params["offset"] == "10"


async def test_files_route_sends_filters_and_paging(client, httpx_mock):
    httpx_mock.add_response(json=FILES_PAGE)
    got = await client.datasets.files(
        DATASET_PID,
        "1.0",
        filters={"contentType": "application/zip", "orderCriteria": "Newest"},
        page=4,
        page_size=20,
    )
    assert got.results[0].label
    request = last_request(httpx_mock)
    assert request.url.path == "/api/v1/datasets/:persistentId/versions/1.0/files"
    assert request.url.params["persistentId"] == DATASET_PID
    assert request.url.params["contentType"] == "application/zip"
    assert request.url.params["orderCriteria"] == "Newest"
    assert request.url.params["limit"] == "20"
    assert request.url.params["offset"] == "80"


async def test_files_route_rejects_unknown_filter_keys_and_values(client):
    with pytest.raises(ConfigurationError):
        await client.datasets.files(DATASET_ID, filters={"nofilter": "x"})
    with pytest.raises(ConfigurationError):
        await client.datasets.files(DATASET_ID, filters={"orderCriteria": "name"})
    with pytest.raises(ConfigurationError):
        await client.datasets.files(DATASET_ID, filters={"accessStatus": "Secret"})


async def test_metadata_route_returns_blocks(client, httpx_mock):
    httpx_mock.add_response(
        json=envelope({"citation": {"displayName": "Citation Metadata"}})
    )
    blocks = await client.datasets.metadata(DATASET_ID)
    assert blocks.names == ["citation"]
    assert last_request(httpx_mock).url.path == (
        f"/api/v1/datasets/{DATASET_ID}/versions/:latest/metadata"
    )


async def test_export_requires_a_persistent_id_and_validates_exporter(client):
    with pytest.raises(ConfigurationError):
        await client.datasets.export(DATASET_ID, "Datacite")
    with pytest.raises(ConfigurationError):
        await client.datasets.export(DATASET_PID, "../etc/passwd")


async def test_export_sends_exporter_persistent_id_and_version(client, httpx_mock):
    httpx_mock.add_response(text="<resource/>")
    text = await client.datasets.export(DATASET_PID, "Datacite", version="1.0")
    assert text == "<resource/>"
    params = last_request(httpx_mock).url.params
    assert params["exporter"] == "Datacite"
    assert params["persistentId"] == DATASET_PID
    assert params["version"] == "1.0"


def test_files_resource_has_no_versions_route(client):
    """The API has no per-file versions route; /files/{id}/versions 404s."""
    assert not hasattr(client.files, "versions")


async def test_files_get_numeric_and_persistent_spellings(client, httpx_mock):
    payload = envelope(file_entry())
    httpx_mock.add_response(json=payload)
    httpx_mock.add_response(json=payload)
    got = await client.files.get(FILE_ID)
    assert got.file_id == FILE_ID
    await client.files.get(FILE_PID)
    paths = [r.url.path for r in httpx_mock.get_requests()]
    assert paths == [
        f"/api/v1/files/{FILE_ID}",
        "/api/v1/files/:persistentId",
    ]
    assert httpx_mock.get_requests()[-1].url.params["persistentId"] == FILE_PID


async def test_access_datafile_builds_route_and_query(settings, httpx_mock, tmp_path):
    httpx_mock.add_response(content=b"data")
    async with DataverseClient(settings=settings) as client:
        target = await client.access.datafile(
            FILE_PID, tmp_path / "dv-test-file.bin", output_format="original"
        )
    assert target.name == "dv-test-file.bin"
    request = httpx_mock.get_requests()[-1]
    assert request.url.path == "/api/v1/access/datafile/:persistentId"
    assert request.url.params["persistentId"] == FILE_PID
    assert request.url.params["format"] == "original"


async def test_access_dataset_builds_route_and_query(settings, httpx_mock, tmp_path):
    httpx_mock.add_response(content=b"PK")
    async with DataverseClient(settings=settings) as client:
        await client.access.dataset(DATASET_ID, tmp_path / "dv-test-dataset.zip")
    request = httpx_mock.get_requests()[-1]
    assert request.url.path == f"/api/v1/access/dataset/{DATASET_ID}"
    # the route answers 406 to the client-wide JSON Accept header
    assert request.headers["Accept"] == "application/zip"


async def test_info_routes(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("info_version.json"))
    httpx_mock.add_response(json=envelope({"message": "dataverse.harvard.edu"}))
    httpx_mock.add_response(json=load_fixture("info_export_formats.json"))
    assert (await client.info.version()).version
    assert (await client.info.server()).server == "dataverse.harvard.edu"
    names = (await client.info.export_formats()).names
    assert "Datacite" in names
    paths = [r.url.path for r in httpx_mock.get_requests()]
    assert paths == [
        "/api/v1/info/version",
        "/api/v1/info/server",
        "/api/v1/info/exportFormats",
    ]


async def test_metadatablocks_list_and_one_block(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("metadatablocks.json"))
    httpx_mock.add_response(json=load_fixture("metadatablock_citation.json"))
    httpx_mock.add_response(json=load_fixture("metadatablock_citation.json"))
    blocks = await client.info.metadatablocks()
    assert "citation" in [block.name for block in blocks]
    defined = await client.info.metadatablock("citation")
    assert defined.field_names[0] == "title"
    assert defined.fields["title"].type == "TEXT"
    bare = await client.info.metadatablock("citation", return_field_types=False)
    assert bare.name == "citation"
    requests = httpx_mock.get_requests()
    assert requests[0].url.path == "/api/v1/metadatablocks"
    assert requests[1].url.path == "/api/v1/metadatablocks/citation"
    assert requests[1].url.params["returnDatasetFieldTypes"] == "true"
    assert "returnDatasetFieldTypes" not in requests[2].url.params


async def test_metrics_single_count_monthly_and_month(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("metric_datasets.json"))
    httpx_mock.add_response(json=load_fixture("metric_datasets_monthly.json"))
    httpx_mock.add_response(json=envelope({"count": 7}))
    got = await client.metrics.get("datasets", parent_alias=SMALL_ALIAS)
    assert got.count == 120635
    monthly = await client.metrics.get("datasets/bySubject", monthly=True)
    assert monthly.count is None and len(monthly.data) > 0
    await client.metrics.get("dataverses", month="2024-06", data_location="local")
    requests = httpx_mock.get_requests()
    assert requests[0].url.path == "/api/v1/info/metrics/datasets"
    assert requests[0].url.params["parentAlias"] == SMALL_ALIAS
    assert requests[1].url.path == "/api/v1/info/metrics/datasets/bySubject/monthly"
    assert requests[2].url.path == "/api/v1/info/metrics/dataverses/toMonth/2024-06"
    assert requests[2].url.params["dataLocation"] == "local"


async def test_metrics_rejects_bad_input(client):
    with pytest.raises(ConfigurationError):
        await client.metrics.get("datasets", monthly=True, month="2024-06")
    with pytest.raises(ConfigurationError):
        await client.metrics.get("datasets", days=0)
    with pytest.raises(ConfigurationError):
        await client.metrics.get("datasets", data_location="elsewhere")
    with pytest.raises(ConfigurationError):
        await client.metrics.get("datasets/bySubject/monthly")
    with pytest.raises(ConfigurationError):
        await client.metrics.get("datasets", month="June 2024")


def test_helpers_reject_bad_values():
    with pytest.raises(ConfigurationError):
        normalize_dataset_version("latest")
    with pytest.raises(ConfigurationError):
        validate_month("2024-6")
    with pytest.raises(ConfigurationError):
        validate_metric_name("datasets/bySubject/monthly".replace("/", "//"))
    with pytest.raises(ConfigurationError):
        normalize_dataverse_alias("a/b")


async def test_dataverses_get_root_keeps_colon(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("dataverse_harvard.json"))
    await client.dataverses.get(":root")
    assert last_request(httpx_mock).url.path == "/api/v1/dataverses/:root"


async def test_dataverse_unsupported_operations(client):
    for resource in (client.dataverses, client.datasets, client.files):
        for method in ("search", "collect", "first", "count"):
            with pytest.raises(ConfigurationError):
                await getattr(resource, method)()
        with pytest.raises(ConfigurationError):
            resource.iterate()
    with pytest.raises(ConfigurationError):
        await client.search.exists("46625")


async def test_datasets_versions_forwards_params(client, httpx_mock):
    httpx_mock.add_response(json=envelope([VERSION_PAYLOAD]))
    await client.datasets.versions(DATASET_ID, params={"extra": "1"})
    assert last_params(httpx_mock)["extra"] == "1"


async def test_datasets_and_files_exists_support_pids(client, httpx_mock):
    httpx_mock.add_response(json=DATASET_PAYLOAD)
    httpx_mock.add_response(json=NOT_FOUND, status_code=404)
    httpx_mock.add_response(json=envelope(file_entry()))
    httpx_mock.add_response(json=NOT_FOUND, status_code=404)
    assert await client.datasets.exists(DATASET_PID) is True
    assert await client.datasets.exists(DATASET_PID) is False
    assert await client.files.exists(FILE_PID) is True
    assert await client.files.exists(FILE_PID) is False
    reqs = httpx_mock.get_requests()
    assert reqs[0].url.path == "/api/v1/datasets/:persistentId"
    assert reqs[0].url.params["persistentId"] == DATASET_PID
    assert reqs[2].url.path == "/api/v1/files/:persistentId"
    assert reqs[2].url.params["persistentId"] == FILE_PID


async def test_metrics_monthly_false_with_month_allowed(client, httpx_mock):
    httpx_mock.add_response(json=envelope({"count": 7}))
    await client.metrics.get("dataverses", monthly=False, month="2024-06")
    assert last_request(httpx_mock).url.path == (
        "/api/v1/info/metrics/dataverses/toMonth/2024-06"
    )


async def test_client_accepts_mailto_and_secret_api_key(settings, httpx_mock):
    httpx_mock.add_response(json=load_fixture("info_version.json"))
    async with DataverseClient(
        settings=settings, mailto="user@example.org", api_key="secret-token"
    ) as c:
        await c.info.version()
    req = last_request(httpx_mock)
    assert "user@example.org" in req.headers["User-Agent"]
    assert req.headers["X-Dataverse-key"] == "secret-token"


async def test_dataverses_exists_probes_the_alias(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("dataverse_harvard.json"))
    assert await client.dataverses.exists(ALIAS) is True
    httpx_mock.add_response(json=NOT_FOUND, status_code=404)
    assert await client.dataverses.exists("missing-alias") is False
    paths = [r.url.path for r in httpx_mock.get_requests()]
    assert paths == ["/api/v1/dataverses/harvard", "/api/v1/dataverses/missing-alias"]


async def test_dataset_ids_accept_resolver_urls_and_reject_junk(client, httpx_mock):
    httpx_mock.add_response(json=DATASET_PAYLOAD)
    httpx_mock.add_response(json=DATASET_PAYLOAD)
    await client.datasets.get("https://doi.org/10.7910/DVN/27221")
    await client.datasets.get("hdl:1902.1/12345")
    requests = httpx_mock.get_requests()
    assert requests[0].url.path == "/api/v1/datasets/:persistentId"
    assert requests[0].url.params["persistentId"] == DATASET_PID
    assert requests[1].url.params["persistentId"] == "hdl:1902.1/12345"
    with pytest.raises(ConfigurationError):
        await client.datasets.get("not-numeric")
    assert len(httpx_mock.get_requests()) == 2
