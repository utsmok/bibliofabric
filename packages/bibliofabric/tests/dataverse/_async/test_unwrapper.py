"""The Dataverse unwrapper against both envelope shapes."""

import pytest

from bibliofabric import APIError
from bibliofabric.dataverse.unwrapper import DataverseUnwrapper

from ..conftest import envelope, search_envelope, search_item


def test_results_reads_search_items():
    body = search_envelope([search_item("dataset")])
    assert DataverseUnwrapper().results(body)[0]["global_id"].startswith("doi:")


def test_results_reads_bare_list_answers():
    body = envelope([{"id": 1}, {"id": 2}])
    assert [record["id"] for record in DataverseUnwrapper().results(body)] == [1, 2]


def test_results_raises_for_missing_data():
    with pytest.raises(APIError):
        DataverseUnwrapper().results({"status": "OK"})


def test_item_returns_the_data_member():
    body = envelope({"id": 46625})
    assert DataverseUnwrapper().item(body) == {"id": 46625}


def test_item_raises_for_a_list_answer():
    with pytest.raises(APIError):
        DataverseUnwrapper().item(envelope([{"id": 1}]))


def test_item_raises_for_a_missing_data_member():
    with pytest.raises(APIError):
        DataverseUnwrapper().item({"status": "OK"})


def test_total_reads_total_count():
    assert DataverseUnwrapper().total(search_envelope([], total_count=97)) == 97


def test_total_returns_none_for_list_answers():
    assert DataverseUnwrapper().total(envelope([])) is None


def test_next_cursor_is_always_none():
    assert DataverseUnwrapper().next_cursor(search_envelope([])) is None


def test_meta_keeps_facets_and_search_extras():
    body = search_envelope([search_item()], facets=[{"x": 1}], start=10)
    meta = DataverseUnwrapper().meta(body)
    assert meta["facets"] == [{"x": 1}]
    assert meta["start"] == 10
    assert meta["q"] == "*"
    assert "items" not in meta
    assert "data" not in meta


def test_meta_keeps_envelope_extras_of_list_answers():
    assert DataverseUnwrapper().meta({"status": "OK", "data": [], "totalCount": 5}) == {
        "status": "OK",
        "totalCount": 5,
    }
