"""Unit tests for the bioRxiv envelope unwrapper."""

import pytest
from bibliofabric.exceptions import APIError
from prodromus import ProdromusUnwrapper, check_status, message

STATS_BODY = {
    "messages": {
        "status": "ok",
        "interval": "y",
        "collection": "nothing",
    },
    "bioRxiv content statistics": [
        {"month": "Jan-2013", "year": 2013, "new_papers": "109"},
        {"month": "", "year": "", "new_papers": ""},
    ],
}


def test_message_reads_the_first_list_entry_or_the_object():
    assert message({"messages": [{"status": "ok"}]}) == {"status": "ok"}
    assert message({"messages": {"status": "ok"}}) == {"status": "ok"}
    assert message({}) == {}
    assert message(["not", "a", "dict"]) == {}


def test_check_status_passes_ok_in_any_capitalization():
    check_status({"messages": [{"status": "ok"}]})
    check_status({"messages": [{"status": "OK"}]})


@pytest.mark.parametrize(
    "status",
    [
        "no posts found",
        "no articles found",
        "no articles found for this DOI",
    ],
)
def test_check_status_passes_the_no_found_family(status):
    check_status({"messages": [{"status": status}]})


@pytest.mark.parametrize(
    "status",
    [
        "Both dates must be in yyyy-mm-dd format",
        "no such route",
        "No such server",
    ],
)
def test_check_status_raises_api_error(status):
    with pytest.raises(APIError, match="rejected the request"):
        check_status({"messages": [{"status": status}]})


def test_results_reads_collection_or_the_statistics_key():
    assert ProdromusUnwrapper().results(STATS_BODY)[0]["new_papers"] == "109"
    assert ProdromusUnwrapper().results({"collection": [{"doi": "10.1"}]}) == [
        {"doi": "10.1"}
    ]
    assert ProdromusUnwrapper().results({"collection": None}) == []
    assert ProdromusUnwrapper().results("not a dict") == []


def test_item_returns_the_first_record():
    unwrapper = ProdromusUnwrapper()
    assert unwrapper.item({"collection": [{"doi": "10.1"}]}) == {"doi": "10.1"}
    assert unwrapper.item({"collection": []}) == {}


def test_total_reads_the_message_total_in_both_forms():
    assert ProdromusUnwrapper().total({"messages": [{"total": "43"}]}) == 43
    assert ProdromusUnwrapper().total({"messages": [{"total": 43}]}) == 43
    assert ProdromusUnwrapper().total({"messages": [{"status": "ok"}]}) is None


@pytest.mark.parametrize(
    ("info", "expected"),
    [
        ({"cursor": 0, "count": 30, "total": 61}, "30"),
        ({"cursor": "30", "count": 30, "total": 61}, "60"),
        ({"cursor": 60, "count": 1, "total": 61}, None),
        ({"cursor": -30, "count": 30}, None),
        ({"cursor": 0, "count": 0}, None),
        ({"cursor": 0, "count": -5}, None),
        ({"cursor": 0, "count": 30}, "30"),
        ({"cursor": 0}, None),
        ({}, None),
    ],
)
def test_next_cursor(info, expected):
    body = {"messages": [info], "collection": [{"doi": "10.1"}]}
    assert ProdromusUnwrapper().next_cursor(body) == expected


def test_meta_returns_the_message_object():
    assert ProdromusUnwrapper().meta(
        {"messages": [{"status": "ok", "total": "1"}]}
    ) == {
        "status": "ok",
        "total": "1",
    }
