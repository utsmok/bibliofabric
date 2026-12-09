"""Outgoing request shape and release mapping through the Zenodo routes."""

import pytest

from bibliofabric.exceptions import ConfigurationError, NotFoundError

from ..conftest import (
    CONCEPT_ID,
    LATEST_VERSION,
    PINNED_ID,
    PINNED_VERSION,
    RECORD_ID,
    load_fixture,
    release_record,
    versions_envelope,
)


def request_paths(httpx_mock) -> list[str]:
    """The request paths as they went out, redirects already split off."""
    return [request.url.path for request in httpx_mock.get_requests()]


def last_params(httpx_mock) -> dict[str, str]:
    return dict(httpx_mock.get_requests()[-1].url.params)


def mock_concept_redirect(httpx_mock):
    """The concept record answers with a redirect to the newest version."""
    httpx_mock.add_response(
        status_code=302,
        headers={"Location": f"/api/records/{RECORD_ID}"},
    )
    httpx_mock.add_response(json=load_fixture("release_latest.json"))


async def test_latest_follows_the_concept_redirect(client, httpx_mock):
    mock_concept_redirect(httpx_mock)
    release = await client.releases.latest()
    assert release.record_id == RECORD_ID
    assert release.version == LATEST_VERSION
    assert release.file_key.endswith(".zip")
    assert request_paths(httpx_mock) == [
        f"/api/records/{CONCEPT_ID}",
        f"/api/records/{RECORD_ID}",
    ]


async def test_list_anchors_on_a_version_id_then_walks_versions(client, httpx_mock):
    mock_concept_redirect(httpx_mock)
    httpx_mock.add_response(
        json=versions_envelope([release_record(RECORD_ID)], total=970)
    )
    page = await client.releases.list()
    assert page.total == 970
    assert page.page == 1
    assert [release.record_id for release in page.results] == [RECORD_ID]
    assert last_params(httpx_mock) == {"page": "1", "size": "25"}


async def test_list_forwards_page_and_page_size(client, httpx_mock):
    mock_concept_redirect(httpx_mock)
    httpx_mock.add_response(json=versions_envelope([], total=970))
    await client.releases.list(page=3, page_size=10)
    assert last_params(httpx_mock) == {"page": "3", "size": "10"}


async def test_list_clamps_the_page_size_to_25(client, httpx_mock):
    mock_concept_redirect(httpx_mock)
    httpx_mock.add_response(json=versions_envelope([], total=970))
    await client.releases.list(page_size=100)
    assert last_params(httpx_mock) == {"page": "1", "size": "25"}


async def test_resolve_by_record_id_checks_the_family(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("release_pinned.json"))
    release = await client.releases.resolve(record_id=PINNED_ID)
    assert release.record_id == PINNED_ID
    assert release.version == PINNED_VERSION
    assert request_paths(httpx_mock) == [f"/api/records/{PINNED_ID}"]


async def test_resolve_accepts_a_record_url(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("release_pinned.json"))
    release = await client.releases.resolve(
        record_id=f"https://zenodo.org/records/{PINNED_ID}"
    )
    assert release.record_id == PINNED_ID
    assert request_paths(httpx_mock) == [f"/api/records/{PINNED_ID}"]


async def test_resolve_rejects_a_foreign_record_family(client, httpx_mock):
    httpx_mock.add_response(json=release_record(PINNED_ID, conceptrecid=str(6347574)))
    with pytest.raises(ConfigurationError, match="6347574"):
        await client.releases.resolve(record_id=PINNED_ID)


async def test_resolve_takes_exactly_one_of_version_or_record_id(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="exactly one"):
        await client.releases.resolve(version="v5.17.1", record_id=PINNED_ID)
    assert not httpx_mock.get_requests()


async def test_resolve_without_arguments_returns_the_latest(client, httpx_mock):
    mock_concept_redirect(httpx_mock)
    release = await client.releases.resolve()
    assert release.version == LATEST_VERSION
    assert request_paths(httpx_mock) == [
        f"/api/records/{CONCEPT_ID}",
        f"/api/records/{RECORD_ID}",
    ]


async def test_resolve_version_matches_exactly_and_stops(client, httpx_mock):
    mock_concept_redirect(httpx_mock)
    httpx_mock.add_response(
        json=versions_envelope(
            [
                release_record(RECORD_ID, LATEST_VERSION),
                release_record(PINNED_ID, PINNED_VERSION),
            ],
            total=970,
        )
    )
    release = await client.releases.resolve(version=PINNED_VERSION)
    assert release.record_id == PINNED_ID
    assert len(request_paths(httpx_mock)) == 3  # concept, record, one page


async def test_resolve_version_accepts_a_missing_v_and_prefixes(client, httpx_mock):
    mock_concept_redirect(httpx_mock)
    httpx_mock.add_response(
        json=versions_envelope(
            [
                release_record(RECORD_ID, LATEST_VERSION),
                release_record(PINNED_ID, PINNED_VERSION),
            ],
            total=2,
        )
    )
    release = await client.releases.resolve(version="5.17.1")
    assert release.record_id == PINNED_ID


async def test_resolve_version_walks_until_the_unique_prefix(client, httpx_mock):
    mock_concept_redirect(httpx_mock)
    httpx_mock.add_response(
        json=versions_envelope([release_record(RECORD_ID, LATEST_VERSION)], total=2)
    )
    httpx_mock.add_response(
        json=versions_envelope([release_record(PINNED_ID, PINNED_VERSION)], total=2)
    )
    release = await client.releases.resolve(version=PINNED_VERSION.removesuffix("-0-0"))
    assert release.record_id == PINNED_ID
    assert last_params(httpx_mock) == {"page": "2", "size": "25"}


async def test_resolve_version_stops_at_an_ambiguous_prefix(client, httpx_mock):
    mock_concept_redirect(httpx_mock)
    httpx_mock.add_response(
        json=versions_envelope(
            [
                release_record(RECORD_ID, "v5.16.1-0-0-fixed"),
                release_record(PINNED_ID, "v5.16.1-0-0"),
            ],
            total=2,
        )
    )
    with pytest.raises(ConfigurationError, match="v5.16.1"):
        await client.releases.resolve(version="v5.16.1")


async def test_resolve_version_unknown_raises_not_found(client, httpx_mock):
    mock_concept_redirect(httpx_mock)
    httpx_mock.add_response(
        json=versions_envelope(
            [release_record(RECORD_ID, LATEST_VERSION)],
            total=1,
        )
    )
    with pytest.raises(NotFoundError, match="v9.9.9"):
        await client.releases.resolve(version="v9.9.9")


async def test_resolve_picks_the_newest_of_duplicate_versions(client, httpx_mock):
    mock_concept_redirect(httpx_mock)
    duplicate = release_record(14191274, "v4.134.4-4-3")
    older = release_record(14191203, "v4.134.4-4-3")
    httpx_mock.add_response(json=versions_envelope([duplicate, older], total=2))
    release = await client.releases.resolve(version="v4.134.4-4-3")
    assert release.record_id == 14191274
