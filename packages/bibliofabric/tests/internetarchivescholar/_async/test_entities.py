"""Entity lookups and gets: paths, parameters, headers, misses, and related entities."""

import pytest

from bibliofabric import APIError, ConfigurationError, NotFoundError, RateLimitError
from bibliofabric.internetarchivescholar import (
    Container,
    Creator,
    File,
    InternetArchiveScholarClient,
    Release,
    ReleaseNotFoundError,
    Work,
)

from ..conftest import (
    API,
    BASE_URL,
    CONTAINER_ID,
    CREATOR_ID,
    DOI,
    ISNI,
    JSON,
    ORCID,
    PMID,
    RELEASE_ID,
    SAMPLE_FILE_SHA1,
    WORK_ID,
    WORK_LEGACY_IDENT,
    load_fixture,
    url,
)

RELEASE = load_fixture("release.json")
CONTAINER = load_fixture("container.json")
WORK = load_fixture("work.json")
CREATOR = load_fixture("creator.json")
FILE = load_fixture("file.json")
NO_RELEASE = load_fixture("error_404_no_release.json")
NO_RELEASE_GET = load_fixture("error_404_get.json")
NO_WORK_LEGACY = load_fixture("error_404_work_legacy.json")


def requests(httpx_mock):
    return httpx_mock.get_requests()


def path_of(request) -> str:
    return request.url.raw_path.decode().split("?", 1)[0]


async def test_lookup_and_get_answer_the_entity_with_the_json_accept_header(
    client, httpx_mock
):
    httpx_mock.add_response(
        url=url(f"{API}/release/lookup", id_type="doi", id_value=DOI),
        json=RELEASE,
        headers=JSON,
    )
    httpx_mock.add_response(
        url=url(f"{API}/release/{RELEASE_ID}"), json=RELEASE, headers=JSON
    )
    looked_up = await client.releases.lookup("doi", DOI)
    fetched = await client.releases.get(RELEASE_ID)
    for release in (looked_up, fetched):
        assert isinstance(release, Release)
        assert release.id == RELEASE_ID and release.doi == DOI and release.pmid == PMID
    first, second = requests(httpx_mock)
    assert path_of(first) == f"{API}/release/lookup"
    assert dict(first.url.params) == {"id_type": "doi", "id_value": DOI}
    assert path_of(second) == f"{API}/release/{RELEASE_ID}"
    assert dict(second.url.params) == {}
    for request in (first, second):
        assert request.headers["accept"] == "application/json"
        assert request.headers["user-agent"].startswith("bibliofabric.")


async def test_show_hidden_adds_the_parameter_to_get_and_lookup(client, httpx_mock):
    httpx_mock.add_response(
        url=url(
            f"{API}/release/lookup", id_type="doi", id_value=DOI, show_hidden="true"
        ),
        json=RELEASE,
        headers=JSON,
    )
    httpx_mock.add_response(
        url=url(f"{API}/release/{RELEASE_ID}", show_hidden="true"),
        json=RELEASE,
        headers=JSON,
    )
    await client.releases.lookup("doi", DOI, show_hidden=True)
    await client.releases.get(RELEASE_ID, show_hidden=True)
    params = [dict(r.url.params) for r in requests(httpx_mock)]
    assert params == [
        {"id_type": "doi", "id_value": DOI, "show_hidden": "true"},
        {"show_hidden": "true"},
    ]


async def test_by_pmid_accepts_a_pubmed_url(client, httpx_mock):
    httpx_mock.add_response(
        url=url(f"{API}/release/lookup", id_type="pmid", id_value=PMID),
        json=RELEASE,
        headers=JSON,
    )
    release = await client.releases.by_pmid("https://pubmed.ncbi.nlm.nih.gov/17375194/")
    assert release.id == RELEASE_ID
    assert dict(requests(httpx_mock)[0].url.params) == {
        "id_type": "pmid",
        "id_value": PMID,
    }


async def test_every_entity_looks_up_on_its_own_route(client, httpx_mock):
    httpx_mock.add_response(
        url=url(
            f"{API}/work/lookup", id_type="legacy_ident", id_value=WORK_LEGACY_IDENT
        ),
        json=WORK,
        headers=JSON,
    )
    httpx_mock.add_response(
        url=url(f"{API}/container/lookup", id_type="issnl", id_value=ISNI),
        json=CONTAINER,
        headers=JSON,
    )
    httpx_mock.add_response(
        url=url(f"{API}/creator/lookup", id_type="orcid", id_value=ORCID),
        json=CREATOR,
        headers=JSON,
    )
    httpx_mock.add_response(
        url=url(f"{API}/file/lookup", id_type="sha1", id_value=SAMPLE_FILE_SHA1),
        json=FILE,
        headers=JSON,
    )
    work = await client.works.lookup("legacy_ident", WORK_LEGACY_IDENT)
    container = await client.containers.lookup("issnl", ISNI)
    creator = await client.creators.by_orcid(f"https://orcid.org/{ORCID}")
    file = await client.files.lookup("sha1", SAMPLE_FILE_SHA1)
    assert isinstance(work, Work) and work.id == WORK_ID
    assert isinstance(container, Container) and container.issnl == ISNI
    assert isinstance(creator, Creator) and creator.orcid == ORCID
    assert isinstance(file, File) and file.sha1 == SAMPLE_FILE_SHA1
    assert [(path_of(r), dict(r.url.params)) for r in requests(httpx_mock)] == [
        (
            f"{API}/work/lookup",
            {"id_type": "legacy_ident", "id_value": WORK_LEGACY_IDENT},
        ),
        (f"{API}/container/lookup", {"id_type": "issnl", "id_value": ISNI}),
        (f"{API}/creator/lookup", {"id_type": "orcid", "id_value": ORCID}),
        (f"{API}/file/lookup", {"id_type": "sha1", "id_value": SAMPLE_FILE_SHA1}),
    ]


async def test_every_entity_gets_by_uuid(client, httpx_mock):
    for route, ident, body in [
        ("work", WORK_ID, WORK),
        ("container", CONTAINER_ID, CONTAINER),
        ("creator", CREATOR_ID, CREATOR),
        ("file", FILE["id"], FILE),
    ]:
        httpx_mock.add_response(
            url=url(f"{API}/{route}/{ident}"), json=body, headers=JSON
        )
    assert (await client.works.get(WORK_ID)).id == WORK_ID
    assert (await client.containers.get(CONTAINER_ID)).id == CONTAINER_ID
    assert (await client.creators.get(CREATOR_ID)).id == CREATOR_ID
    assert (await client.files.get(FILE["id"])).id == FILE["id"]
    assert [path_of(r) for r in requests(httpx_mock)] == [
        f"{API}/work/{WORK_ID}",
        f"{API}/container/{CONTAINER_ID}",
        f"{API}/creator/{CREATOR_ID}",
        f"{API}/file/{FILE['id']}",
    ]


async def test_an_id_type_the_route_rejects_raises_before_the_request(
    client, httpx_mock
):
    with pytest.raises(ConfigurationError, match="got 'doi'"):
        await client.works.lookup("doi", DOI)
    with pytest.raises(ConfigurationError, match="looks an entity up"):
        await client.containers.lookup("doi", DOI)
    with pytest.raises(ConfigurationError, match="non-empty"):
        await client.files.lookup("sha1", "")
    assert requests(httpx_mock) == []


async def test_misses_raise_not_found_with_the_archives_text(client, httpx_mock):
    httpx_mock.add_response(
        url=url(f"{API}/release/lookup", id_type="doi", id_value=DOI),
        status_code=404,
        json=NO_RELEASE,
        headers=JSON,
    )
    httpx_mock.add_response(
        url=url(f"{API}/release/{RELEASE_ID}"),
        status_code=404,
        json=NO_RELEASE_GET,
        headers=JSON,
    )
    httpx_mock.add_response(
        url=url(
            f"{API}/work/lookup",
            id_type="legacy_ident",
            id_value="waaaaaaaaaaaaaaaaaaaaaaaaa",
        ),
        status_code=404,
        json=NO_WORK_LEGACY,
        headers=JSON,
    )
    with pytest.raises(NotFoundError, match="no release found with doi of") as lookup:
        await client.releases.lookup("doi", DOI)
    with pytest.raises(NotFoundError, match="no release with id") as fetched:
        await client.releases.get(RELEASE_ID)
    with pytest.raises(NotFoundError, match="no work with id b0000000") as work:
        await client.works.lookup("legacy_ident", "waaaaaaaaaaaaaaaaaaaaaaaaa")
    for error in (lookup, fetched, work):
        assert (
            error.value.response is not None and error.value.response.status_code == 404
        )
    assert lookup.value.body == NO_RELEASE
    assert dict(requests(httpx_mock)[2].url.params) == {
        "id_type": "legacy_ident",
        "id_value": "waaaaaaaaaaaaaaaaaaaaaaaaa",
    }


async def test_an_unknown_lookup_names_the_miss_but_an_unknown_id_does_not(
    client, httpx_mock
):
    httpx_mock.add_response(
        url=url(f"{API}/release/lookup", id_type="doi", id_value=DOI),
        status_code=404,
        json=NO_RELEASE,
        headers=JSON,
    )
    httpx_mock.add_response(
        url=url(f"{API}/release/{RELEASE_ID}"),
        status_code=404,
        json=NO_RELEASE_GET,
        headers=JSON,
    )
    with pytest.raises(ReleaseNotFoundError):
        await client.releases.by_doi(DOI)
    with pytest.raises(NotFoundError) as caught:
        await client.releases.get(RELEASE_ID)
    assert type(caught.value) is NotFoundError


async def test_exists_reads_the_record_with_get(client, httpx_mock):
    httpx_mock.add_response(
        url=url(f"{API}/release/{RELEASE_ID}"), json=RELEASE, headers=JSON
    )
    httpx_mock.add_response(
        url=url(f"{API}/release/{RELEASE_ID}"),
        status_code=404,
        json=NO_RELEASE_GET,
        headers=JSON,
    )
    assert await client.releases.exists(RELEASE_ID) is True
    assert await client.releases.exists(RELEASE_ID) is False
    assert [r.method for r in requests(httpx_mock)] == ["GET", "GET"]


async def test_the_release_routes_to_its_container_and_work(client, httpx_mock):
    httpx_mock.add_response(
        url=url(f"{API}/release/{RELEASE_ID}/container"), json=CONTAINER, headers=JSON
    )
    httpx_mock.add_response(
        url=url(f"{API}/release/{RELEASE_ID}/work"), json=WORK, headers=JSON
    )
    container = await client.releases.container(RELEASE_ID)
    work = await client.releases.work(RELEASE_ID)
    assert isinstance(container, Container) and container.id == CONTAINER_ID
    assert isinstance(work, Work) and work.id == WORK_ID


async def test_the_generic_list_operations_raise_on_every_entity(client, httpx_mock):
    for resource in (
        client.releases,
        client.works,
        client.containers,
        client.creators,
        client.files,
    ):
        for name in ("search", "iterate", "collect", "first", "count"):
            with pytest.raises(ConfigurationError, match=f"does not support {name}()"):
                getattr(resource, name)()
    assert requests(httpx_mock) == []


async def test_health_returns_true_on_200(client, httpx_mock):
    httpx_mock.add_response(url=url(f"{API}/health"), status_code=200, text="")
    assert await client.health() is True
    assert path_of(requests(httpx_mock)[0]) == f"{API}/health"


async def test_health_returns_false_on_archive_it_html_outage(client, httpx_mock):
    httpx_mock.add_response(
        url=url(f"{API}/health"),
        status_code=200,
        headers={"content-type": "text/html; charset=utf-8"},
        text=(
            "<!DOCTYPE html><html><head><title>Archive-It Error</title></head>"
            "<body><h1>Archive-It is Currently Unavailable</h1></body></html>"
        ),
    )
    assert await client.health() is False
    assert len(requests(httpx_mock)) == 1


async def test_health_accepts_the_empty_html_labelled_body(client, httpx_mock):
    """The live healthy answer is an empty 200 labelled text/html."""
    httpx_mock.add_response(
        url=url(f"{API}/health"),
        status_code=200,
        headers={"content-type": "text/html; charset=utf-8"},
        text="",
    )
    assert await client.health() is True


async def test_health_returns_false_on_a_non_empty_200(client, httpx_mock):
    httpx_mock.add_response(url=url(f"{API}/health"), status_code=200, text="ok")
    assert await client.health() is False


async def test_by_doi_retries_http_200_html_rate_limit_and_succeeds(
    settings, httpx_mock
):
    retry_settings = settings.model_copy(
        update={"max_retries": 2, "max_retry_wait": 0.001}
    )
    lookup_url = url(f"{API}/release/lookup", id_type="doi", id_value=DOI)
    httpx_mock.add_response(
        url=lookup_url,
        status_code=200,
        headers={"content-type": "text/html; charset=utf-8"},
        text="<html><body><h1>Rate limit reached</h1></body></html>",
    )
    httpx_mock.add_response(url=lookup_url, json=RELEASE, headers=JSON)
    seen: list[int] = []
    async with InternetArchiveScholarClient(
        settings=retry_settings, base_url=BASE_URL
    ) as retrying_client:
        retrying_client.add_response_listener(lambda r: seen.append(r.status_code))
        release = await retrying_client.releases.by_doi(DOI)
    assert seen == [200, 200]
    assert release.id == RELEASE_ID
    assert len(requests(httpx_mock)) == 2


async def test_by_doi_exhausts_retries_on_http_200_html_rate_limit(
    settings, httpx_mock
):
    retry_settings = settings.model_copy(
        update={"max_retries": 2, "max_retry_wait": 0.001}
    )
    lookup_url = url(f"{API}/release/lookup", id_type="doi", id_value=DOI)
    for _ in range(3):
        httpx_mock.add_response(
            url=lookup_url,
            status_code=200,
            headers={"content-type": "text/html; charset=utf-8"},
            text="<html><body>Rate limit reached</body></html>",
        )
    async with InternetArchiveScholarClient(
        settings=retry_settings, base_url=BASE_URL
    ) as retrying_client:
        with pytest.raises(RateLimitError, match="rate limit reached"):
            await retrying_client.releases.by_doi(DOI)
    assert len(requests(httpx_mock)) == 3


async def test_by_doi_retries_and_raises_api_error_on_archive_it_html_outage(
    settings, httpx_mock
):
    retry_settings = settings.model_copy(
        update={"max_retries": 1, "max_retry_wait": 0.001}
    )
    lookup_url = url(f"{API}/release/lookup", id_type="doi", id_value=DOI)
    for _ in range(2):
        httpx_mock.add_response(
            url=lookup_url,
            status_code=200,
            headers={"content-type": "text/html; charset=utf-8"},
            text="<!DOCTYPE html><html><title>Archive-It is Currently Unavailable</title></html>",
        )
    async with InternetArchiveScholarClient(
        settings=retry_settings, base_url=BASE_URL
    ) as retrying_client:
        with pytest.raises(APIError, match="Archive-It outage") as caught:
            await retrying_client.releases.by_doi(DOI)
    assert not isinstance(caught.value, RateLimitError)
    assert len(requests(httpx_mock)) == 2
