"""Parsing and model tests over trimmed real XML bodies."""

from datetime import date
from xml.etree import ElementTree

import pytest

from bibliofabric.exceptions import APIError
from bibliofabric.re3data import Re3dataFilters, Repository, RepositorySummary
from bibliofabric.re3data.record import (
    parse_repository,
    parse_repository_list,
)
from bibliofabric.re3data.unwrapper import Re3dataUnwrapper

from .conftest import DETAIL_XML, LIST_XML, MINIMAL_XML


def summary_records() -> list[dict]:
    root = ElementTree.fromstring(LIST_XML)
    return parse_repository_list(root)["repositories"]


class TestListParsing:
    def test_yields_one_dict_per_entry(self):
        assert len(summary_records()) == 2

    def test_summary_fields(self):
        first = summary_records()[0]
        assert first["id"] == "r3d100010299"
        assert first["doi"] == "https://doi.org/10.17616/R3989R"
        assert first["name"] == "World Data Center for Climate"
        assert first["link"]["@rel"] == "self"

    def test_summary_validates_into_the_model(self):
        first = RepositorySummary.model_validate(summary_records()[0])
        assert first.id == "r3d100010299"
        assert first.name == "World Data Center for Climate"
        assert first.link is not None
        assert first.link.href is not None
        assert first.link.href.endswith("/repository/r3d100010299")

    def test_minimal_summary_keeps_missing_fields_none(self):
        second = RepositorySummary.model_validate(summary_records()[1])
        assert second.id == "r3d100014169"
        assert second.doi is None
        assert second.link is None


class TestRepositoryParsing:
    def test_identifiers_and_name(self):
        repository = Repository.model_validate(
            parse_repository(ElementTree.fromstring(DETAIL_XML))
        )
        assert repository.re3data_id == "r3d100010468"
        assert repository.doi == "https://doi.org/10.17616/R3QP53"
        assert repository.name == "Zenodo"
        assert repository.repository_name is not None
        assert repository.repository_name.language == "eng"

    def test_scalar_nested_elements_are_wrapped(self):
        repository = Repository.model_validate(
            parse_repository(ElementTree.fromstring(DETAIL_XML))
        )
        assert len(repository.repository_identifiers) == 1
        assert repository.repository_identifiers[0].identifier_type == "FAIRsharing"
        assert len(repository.subjects) == 1
        assert repository.subjects[0].subject_id == "4"
        assert repository.subjects[0].subject_scheme == "DFG"
        assert len(repository.institutions) == 1
        assert repository.institutions[0].institution_additional_names[0].name == "CERN"
        assert (
            repository.institutions[0].institution_identifiers[0].identifier_url
            is not None
        )
        assert (
            repository.institutions[0]
            .institution_identifiers[0]
            .identifier_url.endswith("01ggx4157")
        )

    def test_repeated_elements_and_controlled_values(self):
        repository = Repository.model_validate(
            parse_repository(ElementTree.fromstring(DETAIL_XML))
        )
        assert repository.types == ["other"]
        assert repository.additional_names[0].name == "ZENODO"
        assert repository.additional_names[0].language == "fra"
        assert repository.syndications[0].syndication_type == "ATOM"
        assert repository.repository_languages == ["eng"]
        assert repository.keywords == ["FAIR"]
        assert repository.software == ["InvenioRDM"]
        assert repository.pid_systems == ["DOI"]
        assert repository.apis[0].api_type == "OAI-PMH"
        assert repository.versioning == "yes"

    def test_access_and_license_blocks(self):
        repository = Repository.model_validate(
            parse_repository(ElementTree.fromstring(DETAIL_XML))
        )
        assert repository.database_access is not None
        assert repository.database_access.database_access_type == "open"
        assert repository.database_access.database_access_restrictions == [
            "registration"
        ]
        assert repository.data_accesses[0].data_access_type == "restricted"
        assert repository.data_accesses[0].data_access_restrictions == ["registration"]
        assert repository.database_licenses[0].license_name == "CC0"
        assert repository.data_licenses[0].license_name == "CC0"
        assert repository.data_upload_licenses[0].license_name == "Policies"

    def test_dates_parse_and_funding_nests(self):
        repository = Repository.model_validate(
            parse_repository(ElementTree.fromstring(DETAIL_XML))
        )
        assert repository.start_date == date(2013, 5, 8)
        assert repository.entry_date == date(2013, 6, 13)
        assert repository.last_update == date(2026, 5, 7)
        assert repository.end_date is None
        assert (
            repository.funding_information[0].funder_identifiers[0].identifier_value
            == "100010661"
        )

    def test_partial_dates_stay_none(self):
        repository = Repository.model_validate(
            {"startDate": "1987", "endDate": "1987-06"}
        )
        assert repository.start_date is None
        assert repository.end_date is None

    def test_end_date_inside_an_offline_element_parses(self):
        # r3d100011249 serves <r3d:endDate><r3d:offline>2024-02-29</r3d:offline></r3d:endDate>.
        repository = Repository.model_validate({"endDate": {"offline": "2024-02-29"}})
        assert repository.end_date == date(2024, 2, 29)

    def test_minimal_body_validates(self):
        repository = Repository.model_validate(
            parse_repository(ElementTree.fromstring(MINIMAL_XML))
        )
        assert repository.re3data_id == "r3d100000001"
        assert repository.name == "Odum Institute Archive Dataverse"
        assert repository.subjects == []
        assert repository.start_date is None

    def test_wrong_root_is_rejected(self):
        root = ElementTree.fromstring(LIST_XML)
        with pytest.raises(ElementTree.ParseError, match="expected <re3data> root"):
            parse_repository(root)


class TestFilters:
    def test_model_dumps_only_present_fields(self):
        assert Re3dataFilters().model_dump(exclude_none=True, by_alias=True) == {}

    def test_model_dumps_present_fields(self):
        filters = Re3dataFilters(countries="NZL", subjects=["1", "2"])
        dumped = filters.model_dump(exclude_none=True, by_alias=True)
        assert dumped == {"countries": "NZL", "subjects": ["1", "2"]}


def test_unwrapper_raises_for_a_wrong_shaped_body():
    """A broken answer must not read as a search without matches."""
    unwrapper = Re3dataUnwrapper()
    with pytest.raises(APIError, match="repositories document"):
        unwrapper.results({"no": "repositories key"})
    with pytest.raises(APIError, match="not a record"):
        unwrapper.results({"repositories": [{"r3d:identifier": "1"}, "junk"]})
    with pytest.raises(APIError, match="repository record"):
        unwrapper.item("not xml at all")


def test_unwrapper_reads_the_detail_body_and_one_entry_lists():
    unwrapper = Re3dataUnwrapper()
    root = ElementTree.fromstring(DETAIL_XML)
    detail = parse_repository(root)
    assert unwrapper.item(detail) == detail
    listing = parse_repository_list(ElementTree.fromstring(LIST_XML))
    assert unwrapper.item(listing) == listing["repositories"][0]
