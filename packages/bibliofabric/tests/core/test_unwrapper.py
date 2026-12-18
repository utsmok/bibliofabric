"""Unit tests for the shared response unwrappers."""

import pytest

from bibliofabric import APIError
from bibliofabric.unwrap import NullUnwrapper


def test_results_returns_non_dict_members_as_they_arrived():
    """A malformed member reaches validation instead of vanishing."""
    body: list[dict[str, str] | str | int | None] = [
        {"id": "a"},
        "malformed",
        3,
        None,
    ]
    assert NullUnwrapper().results(body) == [{"id": "a"}, "malformed", 3, None]


def test_results_still_requires_a_list():
    with pytest.raises(APIError):
        NullUnwrapper().results({"results": []})
