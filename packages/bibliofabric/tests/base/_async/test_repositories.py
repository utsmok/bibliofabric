"""The repository routes ListRepositories and ListProfile (mocked)."""

from datetime import datetime

import pytest

from bibliofabric import APIError

from ..conftest import load_fixture


def xml_response(httpx_mock, name: str, status_code: int = 200):
    httpx_mock.add_response(
        status_code=status_code,
        content=load_fixture(name),
        headers={"content-type": "application/xml; charset=utf-8"},
    )


async def test_list_parses_repositories(httpx_mock, client):
    xml_response(httpx_mock, "repositories.xml")
    repositories = await client.repositories.list()
    request = httpx_mock.get_requests()[0]
    assert request.url.params["func"] == "ListRepositories"
    assert "coll" not in request.url.params
    assert [repository.internal_name for repository in repositories] == [
        "fthsaugsburg",
        "fthslandshut",
    ]
    first = repositories[0]
    assert first.name == "OPUS-Publikationsserver der Hochschule Augsburg"
    assert first.name_en == "OPUS-Publication Server of Hochschule Augsburg"
    assert first.activation_date == datetime(2020, 8, 26)


async def test_list_scopes_to_a_collection(httpx_mock, client):
    xml_response(httpx_mock, "repositories.xml")
    await client.repositories.list(coll="ceu")
    request = httpx_mock.get_requests()[0]
    assert request.url.params["coll"] == "ceu"


async def test_profile_parses_the_counts(httpx_mock, client):
    xml_response(httpx_mock, "repository_profile.xml")
    profile = await client.repositories.profile("ftubbiepub")
    request = httpx_mock.get_requests()[0]
    assert request.url.params["func"] == "ListProfile"
    assert request.url.params["target"] == "ftubbiepub"
    assert profile.name == "PUB-Publikationen an der Universität Bielefeld"
    assert profile.name_en == "PUB-Publications at Bielefeld University"
    assert profile.country == "de"
    assert profile.num_records == 69223
    assert profile.num_oa_records == 12790
    assert profile.num_oa_cc_records == 1525
    assert profile.num_oa_pd_records == 118
    assert profile.num_non_oa_records == 56424
    assert profile.activation_date == datetime(2011, 10, 7)


async def test_error_body_raises_api_error(httpx_mock, client):
    xml_response(httpx_mock, "error.xml", status_code=400)
    with pytest.raises(APIError, match="Collection 'xyz' not found"):
        await client.repositories.list(coll="xyz")
