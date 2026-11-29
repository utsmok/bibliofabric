"""The unwrapper raises on upstream error envelopes and foreign bodies.

The ``ResponseUnwrapper`` protocol passes the body alone, so these errors
carry no HTTP context; the client's own readers attach it.
"""

import pytest

from bibliofabric.doi.unwrapper import DoiUnwrapper
from bibliofabric.exceptions import APIError, ValidationError


def test_item_returns_the_object_body():
    assert DoiUnwrapper().item({"handle": "10.1038/nature12373"}) == {
        "handle": "10.1038/nature12373"
    }


@pytest.mark.parametrize("body", [["not", "an", "object"], "nope", 42])
def test_item_rejects_a_body_that_is_not_an_object(body):
    with pytest.raises(ValidationError, match="instead of a JSON object"):
        DoiUnwrapper().item(body)


@pytest.mark.parametrize("method", ["results", "item"])
def test_readers_raise_on_an_error_envelope(method):
    unwrapper = DoiUnwrapper()
    with pytest.raises(APIError, match="doi.org rejected the request"):
        getattr(unwrapper, method)({"errors": ["too many requests"]})


def test_results_keeps_the_object_entries_of_a_list():
    body = [{"DOI": "10.1/x"}, "skipped-later-by-the-client"]
    assert DoiUnwrapper().results(body) == [{"DOI": "10.1/x"}]
