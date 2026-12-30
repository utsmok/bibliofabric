"""Parsing: envelope semantics and the record models."""

import pytest

from bibliofabric import APIError, NotFoundError, ValidationError

from ..conftest import (
    by_id_page,
    funder,
    publication,
    publisher,
    repository,
    retrieve_page,
)


async def test_search_returns_typed_records_and_total(client, httpx_mock):
    httpx_mock.add_response(
        json=retrieve_page([funder()], totalHits=7, next_search_after='["58"]')
    )
    page = await client.funders.search()
    assert page.total == 7
    assert page.next_cursor == '["58"]'
    assert page.results[0].id == 57
    assert page.results[0].name[0].name == "European Commission"
    assert page.meta["totalHits"] == 7


async def test_unknown_fields_survive_validation(client, httpx_mock):
    payload = funder()
    payload["brand_new_upstream_field"] = {"nested": [1, 2]}
    httpx_mock.add_response(json=retrieve_page([payload]))
    records = await client.funders.collect()
    assert records[0].id == 57


async def test_on_error_skip_records_bad_records(client, httpx_mock):
    broken = funder()
    broken["id"] = "not-an-integer"
    httpx_mock.add_response(json=retrieve_page([broken, funder()], totalHits=2))
    failures: list[ValidationError] = []
    records = [
        record
        async for record in client.funders.iterate(on_error="skip", failures=failures)
    ]
    assert len(records) == 1
    assert len(failures) == 1
    assert failures[0].raw is not None


async def test_get_returns_one_publication_with_nested_policy(client, httpx_mock):
    httpx_mock.add_response(json=by_id_page([publication()]))
    record = await client.journals.get(6835)
    assert record.entity_type == "journal"
    assert [entry.issn for entry in record.issns] == ["0008-543X", "1097-0142"]
    permitted = record.publisher_policy[0].permitted_oa[0]
    assert permitted.article_version == ["accepted"]
    assert permitted.embargo is None
    assert permitted.license[0].license == "cc_by_nc_nd"


async def test_repository_model_reads_the_opendoar_fields(client, httpx_mock):
    httpx_mock.add_response(json=retrieve_page([repository()]))
    page = await client.repositories.search(filters={"country": "gb"})
    record = page.results[0]
    assert record.entity_type == "institutional"
    assert record.software.name == "DSpace"
    assert record.organisation.country == "gb"
    assert record.content_types == ["journal_articles", "theses_and_dissertations"]


async def test_publisher_model_reads_imprints_and_policies(client, httpx_mock):
    httpx_mock.add_response(json=retrieve_page([publisher()]))
    record = (await client.publishers.search()).results[0]
    assert record.imprints[0].imprint_of_id == 456
    assert record.policies[0].internal_moniker == "Elsevier subscription journals"
    assert record.publications[0].title == "Cancer"


async def test_funder_model_reads_the_policy_sections(client, httpx_mock):
    httpx_mock.add_response(json=retrieve_page([funder()]))
    record = (await client.funders.search()).results[0]
    policy_body = record.open_access_publications_policy.archiving_policy
    assert policy_body.requirement == "requires"
    assert policy_body.where.named_repositories[0].name == "Zenodo"
    data_policy = record.open_access_data_archiving_policy
    assert data_policy.when.following_project_completion == {
        "amount": 12,
        "units": "months",
    }


async def test_get_missing_record_raises_not_found_error_on_empty_items(
    client, httpx_mock
):
    httpx_mock.add_response(json=by_id_page([]))
    with pytest.raises(NotFoundError) as exc_info:
        await client.funders.get(99999999)
    assert exc_info.value.response is not None
    assert exc_info.value.request is not None


async def test_get_missing_journal_raises_not_found_error_on_empty_items(
    client, httpx_mock
):
    httpx_mock.add_response(json=by_id_page([]))
    with pytest.raises(NotFoundError) as exc_info:
        await client.journals.get("0000-0000")
    assert exc_info.value.status_code == 200


async def test_get_non_dict_item_raises_api_error_not_not_found(client, httpx_mock):
    httpx_mock.add_response(json={"items": ["unexpected"]})
    with pytest.raises(APIError) as exc_info:
        await client.journals.get(6835)
    assert not isinstance(exc_info.value, NotFoundError)
    assert exc_info.value.response is not None


async def test_search_empty_items_returns_empty_page(client, httpx_mock):
    httpx_mock.add_response(json=retrieve_page([]))
    page = await client.journals.search()
    assert page.results == []
    assert page.total == 0
    assert page.next_cursor is None
