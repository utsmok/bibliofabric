"""Request shape and response parsing for the annotations, grants, profiles."""

import pytest

from bibliofabric import APIError, ConfigurationError, ValidationError

from ..conftest import (
    ANNOTATIONS_BASE_URL,
    GRIST_BASE_URL,
    annotation_page,
    article_annotation,
    grist_envelope,
    grist_record,
    load_fixture,
)


async def test_annotations_by_article_ids(httpx_mock, client):
    httpx_mock.add_response(json=[article_annotation()])

    records = await client.annotations.by_article_ids(
        "MED:23903748", annotation_type="Chemicals"
    )

    request = httpx_mock.get_requests()[0]
    assert str(request.url).startswith(ANNOTATIONS_BASE_URL)
    assert request.url.path == "/europepmc/annotations_api/annotationsByArticleIds"
    assert request.url.params["articleIds"] == "MED:23903748"
    assert request.url.params["type"] == "Chemicals"
    assert request.url.params["format"] == "JSON"
    assert records[0].annotations[0].exact == "nitrogen"
    assert records[0].annotations[0].tags[0].name == "nitrogen"


async def test_annotations_by_article_ids_join_lists(httpx_mock, client):
    httpx_mock.add_response(json=[article_annotation(), article_annotation("999")])
    await client.annotations.by_article_ids(["MED:1", "MED:2"])
    assert httpx_mock.get_requests()[0].url.params["articleIds"] == "MED:1,MED:2"


async def test_annotations_by_entity(httpx_mock, client):
    httpx_mock.add_response(json=annotation_page())

    page = await client.annotations.by_entity("aspirin", page_size=2)

    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/europepmc/annotations_api/annotationsByEntity"
    assert request.url.params["entity"] == "aspirin"
    assert request.url.params["pageSize"] == "2"
    assert page.results[0].ext_id == "23903748"
    assert page.next_cursor == "265.731278071"


async def test_annotations_by_provider(httpx_mock, client):
    httpx_mock.add_response(json=annotation_page())
    await client.annotations.by_provider("Europe PMC", page_size=2)
    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/europepmc/annotations_api/annotationsByProvider"
    assert request.url.params["provider"] == "Europe PMC"


async def test_annotations_by_relationship(httpx_mock, client):
    httpx_mock.add_response(json=annotation_page())
    await client.annotations.by_relationship("aspirin", "heart")
    request = httpx_mock.get_requests()[0]
    assert request.url.params["firstEntity"] == "aspirin"
    assert request.url.params["secondEntity"] == "heart"


async def test_annotations_by_section(httpx_mock, client):
    httpx_mock.add_response(json=annotation_page())
    await client.annotations.by_section(annotation_type="Diseases")
    request = httpx_mock.get_requests()[0]
    assert request.url.path == (
        "/europepmc/annotations_api/annotationsBySectionAndOrType"
    )
    assert request.url.params["type"] == "Diseases"


async def test_annotations_by_section_needs_a_filter(client):
    with pytest.raises(ConfigurationError):
        await client.annotations.by_section()


async def test_annotations_exhausted_cursor_is_none(httpx_mock, client):
    httpx_mock.add_response(json=annotation_page(nextCursorMark=-1.0))
    page = await client.annotations.by_entity("aspirin")
    assert page.next_cursor is None


async def test_grants_search(httpx_mock, client):
    httpx_mock.add_response(json=grist_envelope())

    response = await client.grants.search("malaria", page=2)

    request = httpx_mock.get_requests()[0]
    assert str(request.url).startswith(GRIST_BASE_URL)
    assert (
        request.url.path
        == "/europepmc/GristAPI/rest/get/query=malaria&format=json&page=2"
    )
    assert "pageSize" not in str(request.url)
    assert response.total == 1739
    record = response.results[0]
    assert record.grant.funder.name == "Wellcome Trust"


async def test_profile_returns_counts(httpx_mock, client):
    httpx_mock.add_response(json=load_fixture("profile.json"))
    response = await client.profiles.profile('AUTH:"Mok S"')
    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/europepmc/webservices/rest/profile"
    assert request.url.params["profiletype"] == "all"
    assert request.url.params["format"] == "json"
    assert response.profile_list.pub_type[0].name == "ALL"


async def test_annotations_by_section_accepts_sub_type_only(httpx_mock, client):
    httpx_mock.add_response(json=annotation_page())

    await client.annotations.by_section(annotation_sub_type="Diseases")

    request = httpx_mock.get_requests()[0]
    assert request.url.params["subType"] == "Diseases"
    assert "type" not in request.url.params


async def test_annotations_by_article_ids_reject_a_non_list_body(httpx_mock, client):
    httpx_mock.add_response(json={"error": "no annotations for this provider"})

    with pytest.raises(APIError) as error:
        await client.annotations.by_article_ids("MED:23903748")

    assert error.value.response is not None
    assert error.value.response.status_code == 200
    assert error.value.request is not None


async def test_annotations_by_article_ids_bad_record_raises_validation_error(
    httpx_mock, client
):
    httpx_mock.add_response(json=[article_annotation(annotations="many")])

    with pytest.raises(ValidationError):
        await client.annotations.by_article_ids("MED:23903748")


async def test_grants_iterate_yields_records(httpx_mock, client):
    httpx_mock.add_response(json=grist_envelope())
    httpx_mock.add_response(json=grist_envelope(records=[]))

    records = [record async for record in client.grants.iterate("malaria")]

    assert len(records) == 1
    assert records[0].grant is not None
    assert records[0].grant.id == "329783"
    assert len(httpx_mock.get_requests()) == 2


async def test_grants_iterate_limit_counts_records(httpx_mock, client):
    httpx_mock.add_response(
        json=grist_envelope(records=[grist_record("1"), grist_record("2")])
    )

    records = [record async for record in client.grants.iterate("malaria", limit=1)]

    assert len(records) == 1
    assert len(httpx_mock.get_requests()) == 1


async def test_grants_iterate_limit_zero_sends_no_request(httpx_mock, client):
    records = [record async for record in client.grants.iterate("malaria", limit=0)]
    assert records == []
    assert httpx_mock.get_requests() == []


async def test_grants_iterate_negative_limit_raises(client):
    with pytest.raises(ConfigurationError):
        [record async for record in client.grants.iterate("malaria", limit=-1)]


async def test_grants_first_returns_the_first_record(httpx_mock, client):
    httpx_mock.add_response(json=grist_envelope())
    grant = await client.grants.first("malaria")
    assert grant is not None
    assert grant.grant is not None
    assert grant.grant.id == "329783"


async def test_grants_first_returns_none_on_an_empty_page(httpx_mock, client):
    httpx_mock.add_response(json=grist_envelope(records=[]))
    assert await client.grants.first("malaria") is None


async def test_grants_count_reads_hit_count(httpx_mock, client):
    httpx_mock.add_response(json=grist_envelope())
    assert await client.grants.count("malaria") == 1739


async def test_grants_count_raises_without_hit_count(httpx_mock, client):
    httpx_mock.add_response(json=grist_envelope(hit_count=""))
    with pytest.raises(ConfigurationError, match="cannot report a total"):
        await client.grants.count("malaria")


async def test_grants_collect_bounds_records(httpx_mock, client):
    httpx_mock.add_response(
        json=grist_envelope(records=[grist_record("1"), grist_record("2")])
    )
    records = await client.grants.collect("malaria", limit=1)
    assert [record.grant.id for record in records] == ["1"]
    assert len(httpx_mock.get_requests()) == 1


async def test_grants_search_glues_params_into_the_path(httpx_mock, client):
    httpx_mock.add_response(json=grist_envelope())

    await client.grants.search("malaria", page=2, params={"desc": "1"})

    request = httpx_mock.get_requests()[0]
    assert request.url.path == (
        "/europepmc/GristAPI/rest/get/query=malaria&format=json&page=2&desc=1"
    )
    assert str(request.url).count("?") == 0


async def test_grants_reject_a_page_below_one(client, httpx_mock):
    with pytest.raises(ConfigurationError):
        await client.grants.search("malaria", page=0)
    assert httpx_mock.get_requests() == []


async def test_profiles_fields_reads_the_search_terms(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("fields.json"))
    fields = await client.profiles.fields()
    assert fields.search_term_list is not None
    assert fields.search_term_list.search_terms[0].term == "ABBR"
    request = httpx_mock.get_requests()[-1]
    assert request.url.path == "/europepmc/webservices/rest/fields"
    assert request.url.params["format"] == "json"
