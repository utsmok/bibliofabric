"""Model and helper checks with no I/O (both variants run them once)."""

import pytest
from pydantic import ValidationError

from bibliofabric import ConfigurationError
from bibliofabric.europepmc import (
    Article,
    ArticleAnnotations,
    Citation,
    GrantRecord,
    ProfileResponse,
    XmlDocument,
    split_article_id,
)
from bibliofabric.europepmc._async.articles import _WRAPPER_ROOT_RE
from bibliofabric.europepmc.models import GrantsResponse
from bibliofabric.europepmc.unwrapper import EuropePmcUnwrapper

from .conftest import (
    FIXTURES,
    citation_record,
    core_record,
    grist_envelope,
    lite_record,
    load_fixture,
)

_UNWRAPPER = EuropePmcUnwrapper()


def test_split_article_id_colon_and_slash():
    assert split_article_id("MED:23903748") == ("MED", "23903748")
    assert split_article_id("PMC/PMC4221854") == ("PMC", "PMC4221854")
    assert split_article_id("ppr/1234") == ("PPR", "1234")


def test_split_article_id_requires_a_source():
    with pytest.raises(ConfigurationError):
        split_article_id("23903748")
    with pytest.raises(ConfigurationError):
        split_article_id("MED:")


def test_lite_record_parses():
    result = Article.model_validate(lite_record())
    assert result.id == "23903748"
    assert result.source == "MED"
    assert result.pub_year == "2013"
    assert result.cited_by_count == 452


def test_core_record_parses_nested_structures():
    result = Article.model_validate(core_record())
    assert result.is_open_access is True
    assert result.journal_info is not None
    assert result.journal_info.journal is not None
    assert result.journal_info.journal.title == "Nature"
    assert result.author_list is not None
    authors = result.author_list.author or []
    author = authors[0]
    assert author.author_id is not None
    assert author.author_id.type == "ORCID"
    assert author.author_id.value == "0000-0002-4189-3154"
    assert result.keyword_list is not None
    assert result.keyword_list.keyword == ["nanodiamond", "thermometry"]


def test_unknown_fields_are_kept():
    result = Article.model_validate(lite_record(someFutureField={"x": 1}))
    assert (result.model_extra or {}).get("someFutureField") == {"x": 1}


def test_citation_record_parses():
    citation = Citation.model_validate(citation_record())
    assert citation.pub_year == 2011

    assert citation.citation_type == "JOURNAL ARTICLE"


def test_grist_record_parses():
    response_records = grist_envelope()
    record = GrantRecord.model_validate(response_records["RecordList"]["Record"][0])
    assert record.person is not None
    assert record.person.family_name == "Asante"
    assert record.grant is not None
    assert record.grant.funder is not None
    assert record.grant.funder.name == "Wellcome Trust"
    assert record.grant.id == "329783"


def test_profile_response_parses():
    profile = ProfileResponse.model_validate(load_fixture("profile.json"))
    assert profile.profile_list is not None
    assert profile.profile_list.source is not None
    counts = {source.name: source.count for source in profile.profile_list.source}
    assert counts["MED"] == 701


def load_fixture_text(name: str) -> str:
    return (FIXTURES / name).read_text()


def records_of(body: dict) -> list[Article]:
    return [Article.model_validate(record) for record in _UNWRAPPER.results(body)]


def test_search_core_fixture_parses():
    body = load_fixture("search_core.json")
    assert _UNWRAPPER.total(body) == 1
    records = records_of(body)
    assert len(records) == 1
    record = records[0]
    assert record.id == "23903748"
    assert record.author_id_list is not None
    orcid = (record.author_id_list.author_id or [])[0]
    assert orcid.value == "0000-0001-5255-1718"


def test_search_core_single_fixture_parses_as_a_record():
    record = Article.model_validate(load_fixture("search_core_single.json"))
    assert record.id == "23903748"
    assert record.affiliation
    assert record.cited_by_count == 720
    assert record.author_id_list is not None
    orcid_values = {author.value for author in record.author_id_list.author_id or []}
    assert "0000-0002-4189-3154" in orcid_values


def test_search_lite_fixture_parses():
    body = load_fixture("search_lite.json")
    assert _UNWRAPPER.total(body) == 5_670_999
    cursor = _UNWRAPPER.next_cursor(body)
    assert cursor is not None and cursor.startswith("AoIIP")
    records = records_of(body)
    assert records
    lite = records[0]
    assert lite.title
    assert lite.author_list is None  # lite records carry no nested structures


def test_search_post_page2_fixture_parses():
    body = load_fixture("search_post_page2.json")
    assert _UNWRAPPER.total(body) == 5_670_999
    records = records_of(body)
    assert records
    assert records[0].pub_year


def test_search_cursor_page2_fixture_parses():
    body = load_fixture("search_cursor_page2.json")
    assert _UNWRAPPER.total(body) == 5_670_999
    assert _UNWRAPPER.next_cursor(body)
    assert records_of(body)


def test_annotations_by_article_fixture_parses():
    records = [
        ArticleAnnotations.model_validate(record)
        for record in load_fixture("annotations_by_article.json")
    ]
    assert len(records) == 1
    record = records[0]
    assert record.ext_id == "23903748"
    assert len(record.annotations or []) == 18
    assert (record.annotations or [])[0].exact == "nitrogen"


def test_annotations_by_entity_fixture_parses():
    body = load_fixture("annotations_by_entity.json")
    records = [ArticleAnnotations.model_validate(r) for r in body["articles"]]
    assert body["nextCursorMark"] == 265.731278071
    first = records[0]
    assert first.ext_id == "31653027"
    assert len(first.annotations or []) == 280


def test_annotations_by_provider_fixture_parses():
    body = load_fixture("annotations_by_provider.json")
    assert body["nextCursorMark"] == 26335.741026912
    assert body["articles"]


@pytest.mark.parametrize(
    ("fixture_name", "list_key", "record_key", "hit_count"),
    [
        pytest.param("citations.json", "citationList", "citation", 712, id="citations"),
        pytest.param(
            "references.json", "referenceList", "reference", 22, id="references"
        ),
    ],
)
def test_citation_page_fixture_parses(fixture_name, list_key, record_key, hit_count):
    body = load_fixture(fixture_name)
    assert body["hitCount"] == hit_count
    records = [Citation.model_validate(r) for r in body[list_key][record_key]]
    assert len(records) == 2
    assert records[0].id


def test_grants_fixture_parses():
    response = GrantsResponse.model_validate(load_fixture("grants.json"))
    assert response.hit_count == "1739"
    records = response.record_list.record if response.record_list else None
    assert records is not None
    record = records[0]
    assert record.grant is not None
    assert record.grant.id == "329783"
    assert record.grant.funder is not None
    assert record.grant.funder.name == "Wellcome Trust"


def test_book_snippet_fixture_is_not_an_error_wrapper():
    text = load_fixture_text("book_snippet.xml")
    assert _WRAPPER_ROOT_RE.match(text) is None
    assert XmlDocument(xml=text).xml.startswith("<?book-my-filename")


def test_meta_excludes_database_link_list():
    body = {
        "hitCount": 1,
        "databaseLinkList": {"databaseLink": [{"accessionId": "Q9Y6K9"}]},
    }
    meta = _UNWRAPPER.meta(body)
    assert meta == {}


def test_article_flags_become_booleans():
    record = Article.model_validate(lite_record(inEPMC="Y", isOpenAccess="N"))
    assert record.in_epmc is True
    assert record.is_open_access is False


def test_article_flags_reject_unknown_strings():
    with pytest.raises(ValidationError):
        Article.model_validate(lite_record(inEPMC="maybe"))


def test_pub_type_list_unwraps_the_dict_shape():
    record = Article.model_validate(
        core_record(pubTypeList={"pubType": ["Journal Article", "review"]})
    )
    assert record.pub_type_list == ["Journal Article", "review"]


def test_hit_count_reads_the_pascal_case_key():
    record = Article.model_validate(lite_record(HitCount=42))
    assert record.hit_count == 42


def test_book_or_report_details_are_typed():
    record = Article.model_validate(
        core_record(bookOrReportDetails={"bookTitle": "A title", "future": 1})
    )
    details = record.book_or_report_details
    assert details is not None
    assert details.book_title == "A title"
    assert (details.model_extra or {}).get("future") == 1


def test_article_list_properties():
    record = Article.model_validate(core_record())
    assert [author.full_name for author in record.authors] != []
    assert record.keywords == ["nanodiamond", "thermometry"]
    empty = Article.model_validate(lite_record())
    assert empty.authors == []
    assert empty.grants == []
    assert empty.mesh_headings == []
    assert empty.chemicals == []
    assert empty.subsets == []
    assert empty.author_ids == []
    assert empty.full_text_urls == []
