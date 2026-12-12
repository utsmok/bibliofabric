"""Unit tests for the bioRxiv envelope unwrapper."""

import pytest

from bibliofabric import APIError
from bibliofabric.rxiv.unwrapper import RxivUnwrapper, _message, check_status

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
    assert _message({"messages": [{"status": "ok"}]}) == {"status": "ok"}
    assert _message({"messages": {"status": "ok"}}) == {"status": "ok"}
    assert _message({}) == {}
    assert _message(["not", "a", "dict"]) == {}


def test_check_status_passes_ok_in_any_capitalization():
    check_status({"messages": [{"status": "ok"}]})
    check_status({"messages": [{"status": "OK"}]})


@pytest.mark.parametrize(
    "status",
    [
        "no posts found",
        "no articles found",
        "no articles found for this DOI",
        "DOI 10.1101/lm.054101.125 not recognizable",
    ],
)
def test_check_status_passes_empty_answer_statuses(status):
    check_status({"messages": [{"status": status}]})


@pytest.mark.parametrize(
    "status",
    [
        "Both dates must be in yyyy-mm-dd format",
        "no such route",
        "No such server",
        "server busy",
    ],
)
def test_check_status_raises_api_error(status):
    with pytest.raises(APIError, match="rejected the request"):
        check_status({"messages": [{"status": status}]})


def test_results_reads_collection_or_the_statistics_key():
    assert RxivUnwrapper().results(STATS_BODY)[0]["new_papers"] == "109"
    assert RxivUnwrapper().results({"collection": [{"doi": "10.1"}]}) == [
        {"doi": "10.1"}
    ]
    with pytest.raises(APIError):
        RxivUnwrapper().results({"collection": None})
    with pytest.raises(APIError):
        RxivUnwrapper().results("not a dict")


def test_item_returns_the_first_record():
    unwrapper = RxivUnwrapper()
    assert unwrapper.item({"collection": [{"doi": "10.1"}]}) == {"doi": "10.1"}
    assert unwrapper.item({"collection": []}) == {}


def test_total_reads_the_message_total_in_both_forms():
    assert RxivUnwrapper().total({"messages": [{"total": "43"}]}) == 43
    assert RxivUnwrapper().total({"messages": [{"total": 43}]}) == 43
    assert RxivUnwrapper().total({"messages": [{"status": "ok"}]}) is None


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
    assert RxivUnwrapper().next_cursor(body) == expected


def test_meta_returns_the_message_object():
    assert RxivUnwrapper().meta({"messages": [{"status": "ok", "total": "1"}]}) == {
        "status": "ok",
        "total": "1",
    }
