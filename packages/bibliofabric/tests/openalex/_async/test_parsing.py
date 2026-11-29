"""Parsing of real OpenAlex payloads into the typed models."""

import pytest

from bibliofabric import Page
from bibliofabric.openalex import (
    GroupByBucket,
    LocationRecord,
    Work,
    reconstruct_abstract,
)
from bibliofabric.openalex.models import (
    APCEntry,
    AwardFunder,
    CitationNormalizedPercentile,
    DehydratedConcept,
    DehydratedTopic,
    HasContent,
    Location,
    OpenAccess,
    Role,
)

from ..conftest import load_fixture


@pytest.mark.parametrize(
    ("resource", "fixture"),
    [
        ("works", "work.json"),
        ("authors", "author.json"),
        ("sources", "source.json"),
        ("institutions", "institution.json"),
        ("topics", "topic.json"),
        ("keywords", "keyword.json"),
        ("publishers", "publisher.json"),
        ("funders", "funder.json"),
        ("awards", "award.json"),
    ],
)
async def test_single_entity_parses_from_real_payload(
    client, httpx_mock, resource, fixture
):
    payload = load_fixture(fixture)
    entity_id = payload["id"].rsplit("/", 1)[-1]
    httpx_mock.add_response(json=payload)
    result = await getattr(client, resource).get(entity_id)
    assert result.id == payload["id"]
    assert result.display_name == payload["display_name"]


async def test_work_parses_drift_fixed_fields(client, httpx_mock):
    payload = load_fixture("work.json")
    httpx_mock.add_response(json=payload)
    work = await client.works.get(payload["id"])
    assert work.title == payload["title"]
    assert work.doi == payload["doi"]
    assert work.is_traditional is True
    assert work.child_works_count == payload["child_works_count"]
    assert work.referenced_works_count == payload["referenced_works_count"]
    assert work.content_urls is not None
    assert work.content_urls.pdf == payload["content_urls"]["pdf"]
    assert work.lineage[0] == payload["lineage"][0]
    assert work.authorships[0].author.id == payload["authorships"][0]["author"]["id"]
    assert work.abstract_inverted_index is not None
    assert isinstance(work.reconstructed_abstract, str)
    assert len(work.reconstructed_abstract.split()) > 5


async def test_funder_parses_awards_not_grants(client, httpx_mock):
    payload = load_fixture("funder.json")
    funder_id = payload["id"].rsplit("/", 1)[-1]
    httpx_mock.add_response(json=payload)
    funder = await client.funders.get(funder_id)
    assert funder.awards_count == payload["awards_count"]
    assert not hasattr(funder, "grants_count")


async def test_award_parses_institution_awarded_list(client, httpx_mock):
    payload = load_fixture("award.json")
    award_id = payload["id"].rsplit("/", 1)[-1]
    httpx_mock.add_response(json=payload)
    award = await client.awards.get(award_id)
    assert isinstance(award.institution_awarded, list)


async def test_award_parses_investigator_affiliation_ids_list(client, httpx_mock):
    # Live awards funded in EUR send ``ids`` as a list of objects, while the
    # fixture carries ``null``; both must validate.
    payload = load_fixture("award.json")
    payload["lead_investigator"] = {
        "given_name": "Ana",
        "affiliation": {
            "name": "UNIVERSITY OF ZAGREB FACULTY OF SCIENCE",
            "ids": [
                {
                    "id": "https://ror.org/02e2c7k09",
                    "type": "ror",
                    "asserted_by": "funder",
                }
            ],
        },
    }
    award_id = payload["id"].rsplit("/", 1)[-1]
    httpx_mock.add_response(json=payload)
    award = await client.awards.get(award_id)
    assert award.lead_investigator
    assert award.lead_investigator.affiliation
    assert [item.id for item in award.lead_investigator.affiliation.ids] == [
        "https://ror.org/02e2c7k09"
    ]
    assert award.lead_investigator.affiliation.ids[0].asserted_by == "funder"


async def test_institution_parses_status_and_repositories(client, httpx_mock):
    payload = load_fixture("institution.json")
    institution_id = payload["id"].rsplit("/", 1)[-1]
    httpx_mock.add_response(json=payload)
    institution = await client.institutions.get(institution_id)
    assert institution.status == payload["status"]
    assert isinstance(institution.repositories, list)


async def test_author_parses_live_only_fields(client, httpx_mock):
    payload = load_fixture("author.json")
    author_id = payload["id"].rsplit("/", 1)[-1]
    httpx_mock.add_response(json=payload)
    author = await client.authors.get(author_id)
    assert author.full_name == payload["full_name"]
    assert author.block_key == payload["block_key"]
    assert author.awards_count == payload["awards_count"]


async def test_search_parses_page_envelope(client, httpx_mock):
    work = load_fixture("work.json")
    body = {
        "meta": {
            "count": 1,
            "next_cursor": "I100",
            "per_page": 25,
            "cost_usd": 0.0001,
        },
        "results": [work],
    }
    httpx_mock.add_response(json=body)
    page = await client.works.search(query="open access")
    assert page.total == 1
    assert page.next_cursor == "I100"
    assert page.results[0].id == work["id"]
    assert page.meta["cost_usd"] == 0.0001
    assert page.meta["per_page"] == 25


async def test_group_by_buckets_parse_nested_groups(client, httpx_mock):
    buckets = load_fixture("group_by.json")["group_by"]
    httpx_mock.add_response(
        json={
            "group_by": buckets,
            "meta": {"count": 105137, "groups_count": 2, "next_cursor": "C2"},
        }
    )
    page = await client.works.group_by("type")
    assert isinstance(page, Page)
    assert page.total == 105137
    assert page.next_cursor == "C2"
    assert page.meta["groups_count"] == 2
    assert "group_by" not in page.meta
    assert all(isinstance(bucket, GroupByBucket) for bucket in page.results)
    assert page.results[0].count == buckets[0]["count"]
    assert page.results[0].groups[0].key_display_name == "article"


async def test_autocomplete_parses_rows(client, httpx_mock):
    rows = load_fixture("autocomplete.json")["results"]
    httpx_mock.add_response(json={"results": rows})
    result = await client.autocomplete("utrecht")
    assert len(result) == len(rows)
    assert httpx_mock.get_requests()[-1].url.params["q"] == "utrecht"


async def test_typed_autocomplete_route(client, httpx_mock):
    rows = load_fixture("autocomplete.json")["results"][:1]
    httpx_mock.add_response(json={"results": rows})
    result = await client.autocomplete("utrecht", entity_type="institutions")
    assert len(result) == 1
    assert httpx_mock.get_requests()[-1].url.path == "/autocomplete/institutions"


async def test_rate_limit_parses_credit_and_cost_fields(client, httpx_mock):
    payload = load_fixture("rate_limit.json")
    httpx_mock.add_response(json=payload)
    status = await client.rate_limit()
    assert status.rate_limit is not None
    assert status.rate_limit.daily_remaining_usd == 0.9929
    assert (
        status.rate_limit.endpoint_costs_usd
        == payload["rate_limit"]["endpoint_costs_usd"]
    )
    assert status.rate_limit.credit_costs == payload["rate_limit"]["credit_costs"]
    assert status.rate_limit.onetime_credits_balance == 0
    assert "api_key" not in repr(status)
    assert "Q0C...AQ3" not in repr(status)


def test_nullable_model_fields_and_2026_additions():
    bucket = GroupByBucket.model_validate({"key": None, "count": 7})
    assert bucket.key is None
    assert bucket.count == 7

    location = LocationRecord.model_validate(
        {"id": "doi:10.1/x", "ids": None, "urls": None}
    )
    assert location.ids == []
    assert location.urls == []

    assert APCEntry.model_validate({"price": None}).price is None
    assert OpenAccess.model_validate({"is_oa": None}).is_oa is None
    assert DehydratedTopic.model_validate({"score": None}).score is None
    assert DehydratedConcept.model_validate({"score": None}).score is None
    cnp = CitationNormalizedPercentile.model_validate(
        {"value": None, "is_in_top_1_percent": None, "is_in_top_10_percent": None}
    )
    assert cnp.value is None and cnp.is_in_top_1_percent is None
    hc = HasContent.model_validate({"pdf": None, "grobid_xml": None})
    assert hc.pdf is None and hc.grobid_xml is None

    work = Work.model_validate(
        {
            "id": "https://openalex.org/W1",
            "rerank_score": 0.91,
            "pull_notice_works": [
                {
                    "id": "https://openalex.org/W2",
                    "display_name": "Retraction Notice",
                    "link_type": "retraction",
                }
            ],
        }
    )
    assert work.rerank_score == 0.91
    assert work.pull_notice_works[0].link_type == "retraction"

    funder = AwardFunder.model_validate(
        {"id": "https://openalex.org/F1", "ror": "https://ror.org/02nr0ka47"}
    )
    assert funder.ror == "https://ror.org/02nr0ka47"

    minimal_work = Work.model_validate({"id": "https://openalex.org/W2"})
    assert minimal_work.cited_by_count is None
    assert minimal_work.locations_count is None
    counted_work = Work.model_validate(
        {"id": "https://openalex.org/W3", "cited_by_count": 0, "locations_count": 2}
    )
    assert counted_work.cited_by_count == 0
    assert counted_work.locations_count == 2


def test_widened_enum_fields_accept_novel_and_null_values():
    loc = Location.model_validate({"version": "preprintVersion"})
    assert loc.version == "preprintVersion"
    assert Location.model_validate({}).version is None

    loc_rec = LocationRecord.model_validate({"version": "customVersion"})
    assert loc_rec.version == "customVersion"
    assert LocationRecord.model_validate({}).version is None

    oa = OpenAccess.model_validate({"oa_status": "platinum"})
    assert oa.oa_status == "platinum"
    assert OpenAccess.model_validate({}).oa_status is None

    role = Role.model_validate({"role": "sponsor", "id": "https://openalex.org/S1"})
    assert role.role == "sponsor"
    assert Role.model_validate({"id": "https://openalex.org/S1"}).role is None


def test_reconstruct_abstract_variants():
    assert reconstruct_abstract(None) is None
    assert reconstruct_abstract({}) is None
    assert reconstruct_abstract({"word": []}) is None
    assert reconstruct_abstract({"Hello": [0], "world": [1]}) == "Hello world"
    assert (
        reconstruct_abstract({"the": [0, 3], "cat": [1], "sat": [2], "mat": [5]})
        == "the cat sat the mat"
    )
