"""The ``ZenodoUnwrapper`` reads the ``hits`` envelope."""

import pytest

from bibliofabric import APIError
from bibliofabric.zenodo.unwrapper import ZenodoUnwrapper


def envelope(**extra):
    return {
        "hits": {"hits": [{"id": 1}, {"id": 2}], "total": 97},
        "links": {"self": "https://zenodo.org/api/records"},
        "aggregations": {"access_status": {"buckets": []}},
        **extra,
    }


def test_results_reads_hits_hits():
    assert ZenodoUnwrapper().results(envelope()) == [{"id": 1}, {"id": 2}]


def test_results_of_shapes_without_hits_is_empty():
    assert ZenodoUnwrapper().results({"hits": {"hits": []}}) == []
    with pytest.raises(APIError):
        ZenodoUnwrapper().results({"message": "no"})
    with pytest.raises(APIError):
        ZenodoUnwrapper().results({"hits": {"hits": "no"}})
    with pytest.raises(APIError):
        ZenodoUnwrapper().results(None)


def test_item_returns_the_record_itself():
    body = {"id": 24378467}
    assert ZenodoUnwrapper().item(body) is body


def test_item_rejects_non_object_bodies():
    unwrapper = ZenodoUnwrapper()
    with pytest.raises(APIError, match="list instead of a JSON object"):
        unwrapper.item([1])
    with pytest.raises(APIError, match="str instead of a JSON object"):
        unwrapper.item("no")


def test_total_reads_hits_total():
    assert ZenodoUnwrapper().total(envelope()) == 97
    assert ZenodoUnwrapper().total({"hits": {}}) is None
    assert ZenodoUnwrapper().total({}) is None


def test_next_cursor_is_always_none():
    assert ZenodoUnwrapper().next_cursor(envelope()) is None


def test_meta_is_the_envelope_minus_hits():
    meta = ZenodoUnwrapper().meta(envelope(page=1, sortBy="bestmatch"))
    assert meta == {
        "links": {"self": "https://zenodo.org/api/records"},
        "aggregations": {"access_status": {"buckets": []}},
        "page": 1,
        "sortBy": "bestmatch",
    }
    assert ZenodoUnwrapper().meta("no") == {}
