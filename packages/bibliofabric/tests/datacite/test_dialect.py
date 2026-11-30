"""Dialect, filters, and helpers: pure tests without I/O (both variants)."""

import pytest
from pydantic import ValidationError

from bibliofabric.datacite import (
    DATACITE_API_BASE_URL,
    DataCiteDoi,
    DataCiteEvent,
    DoiFilters,
    ProviderFilters,
)
from bibliofabric.datacite.dialect import DATACITE_DIALECT
from bibliofabric.datacite.models import Publisher
from bibliofabric.filters import serialize_filter_params

from .conftest import doi_resource, plain_resource


def test_dialect_names_the_bracketed_parameters():
    assert DATACITE_API_BASE_URL == "https://api.datacite.org"
    assert DATACITE_DIALECT.page_size_param == "page[size]"
    assert DATACITE_DIALECT.page_param == "page[number]"
    assert DATACITE_DIALECT.cursor_param == "page[cursor]"
    assert DATACITE_DIALECT.cursor_start == "1"
    assert DATACITE_DIALECT.query_param == "query"
    assert DATACITE_DIALECT.sort_param == "sort"
    assert DATACITE_DIALECT.select_param == "fields[dois]"
    assert DATACITE_DIALECT.max_page_size == 1000
    assert DATACITE_DIALECT.default_page_size == 25
    assert DATACITE_DIALECT.iterate_page_size == 1000


@pytest.mark.parametrize(
    ("filters", "expected"),
    [
        pytest.param(
            DoiFilters(
                client_id="cern.zenodo",
                prefix=["10.5438", "10.5281"],
                has_affiliation=True,
                resource_type_id="dataset",
            ),
            {
                "client-id": "cern.zenodo",
                "prefix": "10.5438,10.5281",
                "has-affiliation": "true",
                "resource-type-id": "dataset",
            },
            id="doi_aliases_join_sequences",
        ),
        pytest.param(
            DoiFilters(resource_type="Text", sample_group="client"),
            {"resource-type": "Text", "sample-group": "client"},
            id="doi_hyphenated_aliases",
        ),
        pytest.param(
            ProviderFilters(focus_area="naturalSciences"),
            {"focus-area": "naturalSciences"},
            id="provider_hyphenated_aliases",
        ),
    ],
)
def test_filter_models_dump_with_aliases(filters, expected):
    assert serialize_filter_params(filters) == expected


def test_filter_params_drop_none_and_empty_values():
    assert serialize_filter_params(DoiFilters(prefix="10.5438", state=None)) == {
        "prefix": "10.5438"
    }
    assert serialize_filter_params(DoiFilters(prefix=[])) == {}


def test_filter_params_accept_plain_mappings():
    params = serialize_filter_params({"prefix": "10.5438", "bogus": 7})
    assert params == {"prefix": "10.5438", "bogus": "7"}
    assert serialize_filter_params(None) == {}


def test_filter_model_allows_extra_fields():
    filters = DoiFilters.model_validate({"not-yet-documented": "x"})
    extra = filters.model_dump(by_alias=True, exclude_none=True)
    assert extra == {"not-yet-documented": "x"}


def test_flatten_merges_attributes_into_the_model():
    record = doi_resource("10.5438/0012", viewCount=7, titles=[{"title": "T"}])
    doi = DataCiteDoi.model_validate(record)
    assert doi.id == "10.5438/0012"
    assert doi.doi == "10.5438/0012"
    assert doi.viewCount == 7
    assert doi.title == "T"
    assert doi.state == "findable"


def test_flatten_keeps_relationships_and_links():
    record = doi_resource(
        "10.5438/0012",
        relationships={
            "client": {"data": {"id": "datacite.datacite", "type": "clients"}}
        },
        links={"self": "https://api.datacite.org/dois/10.5438/0012"},
    )
    doi = DataCiteDoi.model_validate(record)
    assert doi.relationships is not None
    assert doi.client_id == "datacite.datacite"
    assert doi.provider_id is None
    assert doi.links is not None
    assert doi.links["self"].endswith("/dois/10.5438/0012")


def test_flatten_accepts_already_flat_records():
    doi = DataCiteDoi.model_validate({"id": "10.5438/0012", "doi": "10.5438/0012"})
    assert doi.doi == "10.5438/0012"


def test_integer_ids_are_stringified():
    parsed = DataCiteEvent.model_validate(
        plain_resource(12345, "events", **{"relation-type-id": "references"})
    )
    assert parsed.id == "12345"
    assert parsed.relation_type_id == "references"


@pytest.mark.parametrize("bad_id", [True, None])
def test_boolean_and_none_ids_are_rejected_not_stringified(bad_id):
    with pytest.raises(ValidationError):
        DataCiteEvent.model_validate(plain_resource(bad_id, "events"))


def test_envelope_keys_win_over_same_named_attributes():
    record = doi_resource(
        "10.5438/0012",
        id="attribute-id",
        type="attribute-type",
        links={"self": "https://example.org/attribute"},
    )
    doi = DataCiteDoi.model_validate(record)
    assert doi.id == "10.5438/0012"
    assert doi.type == "dois"
    assert doi.links is not None
    assert doi.links["self"] == "https://example.org/attribute"


def test_links_accept_nested_link_objects():
    record = doi_resource(
        "10.5438/0012",
        links={"self": {"href": "https://api.datacite.org/dois/10.5438/0012"}},
    )
    doi = DataCiteDoi.model_validate(record)
    assert doi.links is not None
    assert doi.links["self"]["href"].endswith("/dois/10.5438/0012")


def test_publisher_accepts_string_and_object():
    as_string = DataCiteDoi.model_validate(
        doi_resource("10.5438/0012", publisher="DataCite e.V.")
    )
    assert as_string.publisher == "DataCite e.V."
    as_object = DataCiteDoi.model_validate(
        doi_resource("10.5438/0012", publisher={"name": "DataCite e.V."})
    )
    assert isinstance(as_object.publisher, Publisher)
    assert as_object.publisher.name == "DataCite e.V."
