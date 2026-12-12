"""Query builders and the unwrapper, without I/O."""

import pytest

from bibliofabric import APIError, ConfigurationError
from bibliofabric.doaj import doi_query, issn_query
from bibliofabric.doaj.unwrapper import DoajUnwrapper

from .conftest import envelope


def test_issn_query_normalizes_and_groups():
    assert issn_query("1932-6203") == "issn:1932-6203"
    assert issn_query("19326203") == "issn:1932-6203"


def test_issn_query_accepts_issn_urls():
    assert (
        issn_query("https://portal.issn.org/resource/ISSN/1932-6203")
        == "issn:1932-6203"
    )
    assert issn_query("http://issn.org/issn/19326203") == "issn:1932-6203"


def test_doi_query_accepts_urls_and_strips_prefixes():
    assert doi_query("10.3389/fpubh.2020.00115") == "doi:10.3389/fpubh.2020.00115"
    assert (
        doi_query("https://doi.org/10.3389/fpubh.2020.00115")
        == "doi:10.3389/fpubh.2020.00115"
    )


def test_doi_query_quotes_lucene_specials():
    assert doi_query(
        "10.1002/(sici)1097-4628(19970321)63:12<1591::aid-app4>3.0.co;2-x"
    ) == (
        "doi:10.1002/\\(sici\\)1097\\-4628\\(19970321\\)63\\:12\\<1591\\:"
        "\\:aid\\-app4\\>3.0.co;2\\-x"
    )


def test_identifiers_that_are_not_issn_or_doi_are_rejected():
    with pytest.raises(ConfigurationError, match="not a recognizable ISSN"):
        issn_query("not-an-issn")
    with pytest.raises(ConfigurationError, match="not a recognizable ISSN"):
        issn_query("10.3389/fpubh.2020.00115")
    with pytest.raises(ConfigurationError, match="not a recognizable DOI"):
        doi_query("1932-6203")
    with pytest.raises(ConfigurationError, match="not a recognizable DOI"):
        doi_query("not-a-doi")


@pytest.mark.parametrize("blank", ["", "   "])
def test_blank_identifiers_are_rejected(blank):
    with pytest.raises(ConfigurationError, match="non-empty|recognizable"):
        issn_query(blank)
    with pytest.raises(ConfigurationError, match="non-empty|recognizable"):
        doi_query(blank)


def test_unwrapper_reads_results_total_and_meta():
    body = envelope([{"id": "a"}, {"id": "b"}], total=41, page=2, page_size=50)
    unwrapper = DoajUnwrapper()
    assert unwrapper.results(body) == [{"id": "a"}, {"id": "b"}]
    assert unwrapper.total(body) == 41
    assert unwrapper.meta(body)["page"] == 2
    assert unwrapper.meta(body)["pageSize"] == 50
    assert "results" not in unwrapper.meta(body)


def test_unwrapper_handles_missing_and_broken_envelopes():
    unwrapper = DoajUnwrapper()
    with pytest.raises(APIError):
        unwrapper.results({})
    with pytest.raises(APIError):
        unwrapper.results([])
    assert unwrapper.results({"results": ["not-a-dict", {"id": "a"}]}) == [
        "not-a-dict",
        {"id": "a"},
    ]
    assert unwrapper.total({}) is None
    assert unwrapper.item({"id": "a"}) == {"id": "a"}
    assert unwrapper.next_cursor(envelope([])) is None
