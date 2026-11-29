"""The unwrapper reads top-level JSON list envelopes."""

import pytest

from bibliofabric.exceptions import NotFoundError
from bibliofabric.opencitations.unwrapper import OpenCitationsUnwrapper

from .conftest import citation


def test_results_reads_the_top_level_list():
    body = [citation(), citation(oci="1-2")]
    assert OpenCitationsUnwrapper().results(body) == body


def test_results_drops_non_object_rows():
    assert OpenCitationsUnwrapper().results(["nope", citation()]) == [citation()]


def test_results_of_a_non_list_is_empty():
    assert OpenCitationsUnwrapper().results({"rows": []}) == []


def test_item_returns_the_first_row():
    row = citation()
    assert OpenCitationsUnwrapper().item([row, citation(oci="1-2")]) == row


@pytest.mark.parametrize("body", [[], {"count": "0"}, "nope"])
def test_item_raises_not_found_without_a_row(body):
    with pytest.raises(NotFoundError, match="no row"):
        OpenCitationsUnwrapper().item(body)


def test_total_is_the_list_length_and_next_cursor_is_none():
    unwrapper = OpenCitationsUnwrapper()
    assert unwrapper.total([citation()]) == 1
    assert unwrapper.total([]) == 0
    assert unwrapper.total("nope") is None
    assert unwrapper.next_cursor([citation()]) is None


def test_meta_is_always_empty():
    assert OpenCitationsUnwrapper().meta([citation()]) == {}
