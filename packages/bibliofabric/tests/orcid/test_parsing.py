"""Parsing: real payloads, model coercions, the value wrapper text property."""

import pytest

from bibliofabric import ConfigurationError
from bibliofabric.orcid import (
    ActivitiesSummary,
    Funding,
    OrcidClient,
    OrcidRecord,
    OrcidSettings,
    Person,
    Work,
)
from bibliofabric.orcid.models import (
    ExternalIdentifier,
    FuzzyDate,
    NormalizationFailure,
    PeerReviewsSection,
    ResearchResourcesSection,
    TextValue,
)

from .conftest import load_fixture

ORCID_ID = "0000-0002-1694-233X"


def test_record_from_real_payload():
    record = OrcidRecord.model_validate(load_fixture("record.json"))
    identifier = record.orcid_identifier
    assert identifier is not None and identifier.path == ORCID_ID
    history = record.history
    assert history is not None
    assert history.claimed is True
    assert history.last_modified_date is not None
    assert history.last_modified_date.value == 1758797020758
    person = record.person
    assert person is not None and person.name is not None
    assert person.name.given_names is not None
    assert person.name.given_names.text == "Thomas B."
    summary = record.activities_summary
    assert summary is not None
    works = summary.works
    assert works is not None and works.put_codes()[0] == 145464015
    employments = summary.employments
    assert employments is not None and employments.put_codes() == [85908]
    fundings = summary.fundings
    assert fundings is not None and fundings.put_codes() == [63665]
    assert summary.distinctions is not None
    assert summary.distinctions.affiliation_group == []
    assert summary.qualifications is not None
    assert summary.qualifications.affiliation_group == []


def test_person_from_real_payload():
    person = Person.model_validate(load_fixture("person.json"))
    name = person.name
    assert name is not None
    assert name.family_name is not None
    assert name.family_name.text == "Hickey"
    assert name.path == ORCID_ID
    assert person.biography is None
    urls = person.researcher_urls
    assert urls is not None
    assert [url.url_name for url in urls.researcher_url][:2] == [
        "ISNI ID 0000 0000 2368 8144",
        "Blog",
    ]
    identifiers = person.external_identifiers
    assert identifiers is not None
    identifier = identifiers.external_identifier[0]
    assert identifier.type == "Scopus Author ID"
    assert identifier.put_code == 447495
    other_names = person.other_names
    assert other_names is not None
    assert other_names.other_name[0].content == "Thom Hickey"


def test_activities_from_real_payload():
    summary = ActivitiesSummary.model_validate(load_fixture("activities.json"))
    educations = summary.educations
    assert educations is not None
    group = educations.affiliation_group[0].summaries[0]
    assert group["education-summary"]["put-code"] == 85904
    works = summary.works
    assert works is not None
    first = works.group[0].work_summary[0]
    assert first.title is not None
    assert first.title.title is not None
    assert first.title.title.text == "Parsing and Matching Dates in VIAF"
    services = summary.services
    assert services is not None and services.put_codes() == [10777936]
    peer_reviews = summary.peer_reviews
    assert peer_reviews is not None and peer_reviews.group == []


def test_work_and_funding_from_real_payload():
    work = Work.model_validate(load_fixture("work.json"))
    assert work.put_code == 145464015
    assert work.title is not None
    assert work.title.subtitle is not None
    assert work.title.subtitle.text == "Issue 26, 2014-10-21"
    assert work.journal_title is not None
    assert work.journal_title.text == "Code4Lib Journal"
    assert work.publication_date is not None
    assert work.publication_date.iso() == "2014-10-21"
    citation = work.citation
    assert citation is not None and citation.citation_type == "formatted-unspecified"
    contributors = work.contributors
    assert contributors is not None
    second = contributors.contributor[1].orcid
    assert second is not None and second.path == ORCID_ID
    funding = Funding.model_validate(load_fixture("funding.json"))
    assert funding.put_code == 63665
    organization = funding.organization
    assert organization is not None
    disambiguated = organization.disambiguated_organization
    assert disambiguated is not None
    assert disambiguated.identifier == "http://dx.doi.org/10.13039/100000179"
    assert funding.start_date is not None
    assert funding.start_date.iso() == "1979-08"


def test_title_text_reads_the_main_title():
    work = Work.model_validate(load_fixture("work.json"))
    assert work.title is not None
    assert work.title.text == "Parsing and Matching Dates in VIAF"
    empty = Work.model_validate({"title": {"title": None}})
    assert empty.title is not None
    assert empty.title.text is None


def test_value_accessor_reads_wrapped_text():
    assert TextValue(value="2020").text == "2020"
    assert TextValue(value=None).text is None
    assert FuzzyDate(year=TextValue(value="1977")).iso() == "1977"
    assert (
        FuzzyDate(year=TextValue(value="2014"), month=TextValue(value="10")).iso()
        == "2014-10"
    )


def test_nulls_coerce_and_extras_are_kept():
    work = Work.model_validate(
        {"title": {"title": None}, "journal-title": None, "bogus-extra": 3}
    )
    assert work.title is not None
    assert work.title.title is None
    assert work.journal_title is None
    assert work.model_extra == {"bogus-extra": 3}


def test_null_identifier_list_and_normalization_errors_parse():
    # Both shapes come from live work summaries of 2026-11-28.
    work = Work.model_validate(
        {
            "external-ids": {
                "external-id": [
                    {
                        "external-id-type": "isbn",
                        "external-id-value": "21581118 10774076",
                        "external-id-normalized": None,
                        "external-id-normalized-error": {
                            "error-code": "8001",
                            "error-message": "Cannot normalize identifier value",
                            "transient": True,
                        },
                    }
                ]
            },
            "contributors": {"contributor": None},
        }
    )
    assert work.external_ids is not None
    error = work.external_ids.external_id[0].normalized_error
    assert error is not None
    assert error.error_code == "8001"
    empty = Work.model_validate({"external-ids": {"external-id": None}})
    assert empty.external_ids is not None
    assert empty.external_ids.external_id == []


def test_one_half_of_the_client_credentials_raises():
    settings = OrcidSettings(
        _env_file=None, access_token=None, client_id="APP-1", client_secret=None
    )
    with pytest.raises(ConfigurationError, match="client_secret"):
        OrcidClient(settings=settings)


def test_fuzzy_date_stops_at_the_first_missing_part():
    full = FuzzyDate(
        year=TextValue(value="2014"),
        month=TextValue(value="10"),
        day=TextValue(value="21"),
    )
    assert full.iso() == "2014-10-21"
    assert (
        FuzzyDate(year=TextValue(value="2020"), day=TextValue(value="15")).iso()
        == "2020"
    )
    assert (
        FuzzyDate(year=TextValue(value="2020"), month=TextValue(value="06")).iso()
        == "2020-06"
    )
    assert FuzzyDate(month=TextValue(value="06"), day=TextValue(value="15")).iso() == ""
    assert FuzzyDate().iso() == ""


def test_name_reads_the_credit_name_alias():
    named = Person.model_validate(
        {
            "name": {
                "family-name": {"value": "Hickey"},
                "credit-name": {"value": "T. B. Hickey"},
            }
        }
    )
    name = named.name
    assert name is not None
    assert name.credit_name is not None
    assert name.credit_name.text == "T. B. Hickey"
    record = Person.model_validate(load_fixture("person.json"))
    record_name = record.name
    assert record_name is not None
    assert record_name.credit_name is None


def test_person_external_identifier_carries_normalized_fields():
    identifier = ExternalIdentifier.model_validate(
        {
            "external-id-type": "doi",
            "external-id-value": "10.1088/0026-3700/11/4/305",
            "external-id-normalized": {"value": "doi:10.1088/0026-3700/11/4/305"},
            "external-id-normalized-error": None,
        }
    )
    assert identifier.normalized is not None
    assert identifier.normalized.text == "doi:10.1088/0026-3700/11/4/305"
    assert identifier.normalized_error is None
    broken = ExternalIdentifier.model_validate(
        {
            "external-id-normalized": None,
            "external-id-normalized-error": {
                "error-code": "8001",
                "error-message": "Cannot normalize identifier value",
                "transient": True,
            },
        }
    )
    assert isinstance(broken.normalized_error, NormalizationFailure)
    assert broken.normalized_error.transient is True


def test_peer_reviews_parse_the_three_level_grouping():
    # group[].peer-review-group[].peer-review-summary[] per activities-3.0.xsd.
    section = PeerReviewsSection.model_validate(
        load_fixture("peer_reviews_grouped.json")
    )
    assert section.put_codes() == [31091, 31092]
    first = section.group[0].peer_review_group[0].peer_review_summary[0]
    assert first.review_type == "review"


def test_research_resources_section_groups_and_put_codes():
    section = ResearchResourcesSection.model_validate(
        load_fixture("research_resources.json")
    )
    assert section.put_codes() == [232412]
    assert section.group[0].research_resource_summary[0].put_code == 232412
