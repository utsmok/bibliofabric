"""Safe typed fields, identifier normalizers, settings, redaction, and dialects."""

import pytest
from pydantic import BaseModel, Field, ValidationError as PydanticValidationError

from bibliofabric import ConfigurationError
from bibliofabric.config import BaseApiSettings
from bibliofabric.ids import (
    is_doi,
    is_lei,
    is_raid,
    normalize_arxiv,
    normalize_doi,
    normalize_gnd,
    normalize_isbn,
    normalize_isni,
    normalize_issn,
    normalize_lei,
    normalize_orcid,
    normalize_pmcid,
    normalize_pmid,
    normalize_raid,
    normalize_ror,
    normalize_viaf,
    normalize_wikidata_qid,
    strip_url_prefix,
)
from bibliofabric.paging import QueryDialect
from bibliofabric.types import SafeList, SafeStr
from bibliofabric.utils import sanitize_headers, sanitize_url


class Lists(BaseModel):
    tags: SafeList[str] = Field(default_factory=list)
    name: SafeStr = ""


def test_safe_list_wraps_scalar_string():
    assert Lists.model_validate({"tags": "abc"}).tags == ["abc"]


def test_safe_list_strips_nulls_and_handles_none():
    assert Lists.model_validate({"tags": ["a", None, "b"]}).tags == ["a", "b"]
    assert Lists.model_validate({"tags": None}).tags == []
    assert Lists.model_validate({}).tags == []


def test_safe_list_rejects_dict_and_non_string_scalar():
    with pytest.raises(PydanticValidationError):
        Lists.model_validate({"tags": {"a": "b"}})
    with pytest.raises(PydanticValidationError):
        Lists.model_validate({"tags": 123})


def test_safe_str_coerces_none():
    assert Lists.model_validate({"name": None}).name == ""


def test_normalize_doi():
    assert normalize_doi("https://doi.org/10.1234/ABC.def") == "10.1234/abc.def"
    assert normalize_doi("http://dx.doi.org/10.1234/x") == "10.1234/x"
    assert normalize_doi("doi:10.1234/x") == "10.1234/x"
    assert normalize_doi("  10.1234/X ") == "10.1234/x"


def test_is_doi():
    assert is_doi("10.1234/abc")
    assert is_doi("https://doi.org/10.1234/abc")
    assert not is_doi("https://example.com/10.1234/abc")
    assert not is_doi("not-a-doi")


def test_normalize_lei():
    assert normalize_lei("529900IYQRX2JSSIZA36") == "529900IYQRX2JSSIZA36"
    assert (
        normalize_lei("https://search.gleif.org/#/records/529900iyqrx2jssiza36")
        == "529900IYQRX2JSSIZA36"
    )
    assert normalize_lei(" 529900-IYQRX2-JSSIZA36 ") == "529900IYQRX2JSSIZA36"
    assert normalize_lei("nope") == "NOPE"


def test_is_lei():
    # Real LEIs from live GLEIF records.
    assert is_lei("529900IYQRX2JSSIZA36")
    assert is_lei("3358006NHDBD9D603178")
    assert is_lei("213800WAVVOPS85N2205")
    assert is_lei("https://search.gleif.org/#/records/549300O2RJD085G2U755")
    # Wrong check digits, wrong length, letter in the check digits, and a
    # non-ASCII character all fail.
    assert not is_lei("529900IYQRX2JSSIZA37")
    assert not is_lei("529900IYQRX2JSSIZA3")
    assert not is_lei("529900IYQRX2JSSIZA3X")
    assert not is_lei("52990ØIYQRX2JSSIZA36")


def test_normalize_raid():
    # Real RAiD handles from live Federation API records.
    assert normalize_raid("10.26259/488751") == "10.26259/488751"
    assert normalize_raid("https://raid.org/10.26259/488751") == "10.26259/488751"
    assert normalize_raid("http://www.raid.org/10.26259/488751/") == "10.26259/488751"
    assert normalize_raid("raid.org/10.71826/49d31b1d") == "10.71826/49d31b1d"
    assert (
        normalize_raid("https://raid.org.au/102.100.100/demo-0001")
        == "102.100.100/demo-0001"
    )
    assert normalize_raid(" 10.26259/488751 ") == "10.26259/488751"
    assert normalize_raid("10.26259/488751#frag") == "10.26259/488751"
    # Handle suffixes are case-sensitive, so case is kept.
    assert normalize_raid("10.71826/49D31B1D") != "10.71826/49d31b1d"


def test_is_raid():
    assert is_raid("10.26259/488751")
    assert is_raid("https://raid.org/10.26259/488751")
    assert is_raid("https://raid.org/10.71826/49d31b1d")
    assert is_raid("102.100.100/demo-0001")
    assert is_raid("10.71790/AB12CD34")
    # Wrong shapes: no dotted prefix, no suffix, extra path, a bare number,
    # and non-identifier text all fail.
    assert not is_raid("488751/10.26259")
    assert not is_raid("10.26259")
    assert not is_raid("10.26259/")
    assert not is_raid("https://raid.org/10.26259/488751/more")
    assert not is_raid("12345678")
    assert not is_raid("not-a-raid")


def test_normalize_orcid():
    assert (
        normalize_orcid("https://orcid.org/0000-0002-1825-0097")
        == "0000-0002-1825-0097"
    )
    assert (
        normalize_orcid("https://orcid.org/0000-0002-1825-0097/")
        == "0000-0002-1825-0097"
    )
    assert normalize_orcid("000000021825009x") == "0000-0002-1825-009X"
    assert normalize_orcid("orcid:0000-0002-1825-0097") == "0000-0002-1825-0097"
    # Arbitrary 16-char non-ORCID strings must not be hyphenated.
    assert normalize_orcid("abcdefghijklmnop") == "abcdefghijklmnop"


def test_normalize_ror():
    assert normalize_ror("https://ror.org/0524b2x58") == "0524b2x58"
    assert normalize_ror("https://ror.org/0524b2x58/") == "0524b2x58"
    assert normalize_ror("ror:0524B2X58") == "0524b2x58"
    assert normalize_ror("ror.org/0524b2x58") == "0524b2x58"
    assert normalize_ror("https://www.ror.org/0524b2x58") == "0524b2x58"
    assert normalize_ror("http://www.ror.org/0524b2x58") == "0524b2x58"
    assert normalize_ror("www.ror.org/0524b2x58") == "0524b2x58"


def test_normalize_issn():
    assert normalize_issn("20493630") == "2049-3630"
    assert normalize_issn("2049-3630") == "2049-3630"
    assert normalize_issn("2049363x") == "2049-363X"
    # ISSN resolver URLs (promised by the bibliofabric.doaj docs).
    assert (
        normalize_issn("https://portal.issn.org/resource/ISSN/2049-3630") == "2049-3630"
    )
    assert normalize_issn("https://issn.org/issn/20493630") == "2049-3630"
    assert normalize_issn("https://portal.issn.org/resource/ISSN/2049-3630#feed") == (
        "2049-3630"
    )
    assert normalize_issn("urn:issn:2049-3630") == "2049-3630"
    assert normalize_issn("ISSN 2049-3630") == "2049-3630"


def test_strip_url_prefix():
    assert (
        strip_url_prefix("https://openalex.org/W1", ["https://openalex.org/"]) == "W1"
    )
    assert strip_url_prefix("W1", ["https://openalex.org/"]) == "W1"


@pytest.mark.parametrize(
    ("function", "value", "expected"),
    [
        # Resolver URL, scheme prefix, and bare forms, one identifier per group.
        (
            normalize_isbn,
            "https://www.worldcat.org/isbn/0-306-40615-2",
            "9780306406157",
        ),
        (normalize_isbn, "978-0-306-40615-7", "9780306406157"),
        (normalize_isbn, "isbn:0306406152", "9780306406157"),
        # A trailing slash on the resolver URL must not survive into the id.
        (
            normalize_isbn,
            "https://www.worldcat.org/isbn/0-306-40615-2/",
            "9780306406157",
        ),
        # A broken ISBN-10 check digit is not converted.
        (normalize_isbn, "0-306-40615-9", "0306406159"),
        # Unicode superscript digits neither crash nor count as digits.
        (normalize_isbn, "03064061²2", "03064061²2"),
        (
            normalize_isni,
            "https://isni.org/isni/0000000121097254",
            "0000 0001 2109 7254",
        ),
        (normalize_isni, "ISNI:0000 0001 2109 725x", "0000 0001 2109 725X"),
        (normalize_isni, "0000000121", "0000000121"),
        (
            normalize_isni,
            "https://isni.org/isni/0000000121097254/",
            "0000 0001 2109 7254",
        ),
        (normalize_arxiv, "https://arxiv.org/abs/1706.03762v7", "1706.03762v7"),
        (normalize_arxiv, "arXiv:HEP-TH/9901001", "hep-th/9901001"),
        # The version suffix is lowercased like the rest of the id.
        (normalize_arxiv, "1706.03762V1", "1706.03762v1"),
        (normalize_arxiv, "https://arxiv.org/abs/1706.03762V7/", "1706.03762v7"),
        (normalize_pmid, "https://pubmed.ncbi.nlm.nih.gov/12345678/", "12345678"),
        (normalize_pmid, "PMID:12345678", "12345678"),
        (
            normalize_pmcid,
            "https://pmc.ncbi.nlm.nih.gov/articles/PMC1234567/",
            "PMC1234567",
        ),
        (normalize_pmcid, "pmc:1234567", "PMC1234567"),
        (normalize_pmcid, "pmcid:pmc1234567", "PMC1234567"),
        (normalize_pmcid, "pmc:1²", "1²"),
        (normalize_wikidata_qid, "https://www.wikidata.org/wiki/Q42#P3153", "Q42"),
        (normalize_wikidata_qid, "http://www.wikidata.org/entity/Q42", "Q42"),
        (normalize_wikidata_qid, "wd:p3153", "P3153"),
        # A fragment after the trailing slash must not leave the slash behind.
        (normalize_wikidata_qid, "https://www.wikidata.org/wiki/Q42/#P3153", "Q42"),
        # Bare (non-www) host.
        (normalize_wikidata_qid, "https://wikidata.org/wiki/Q42", "Q42"),
        # Property namespace URLs return the bare property id.
        (
            normalize_wikidata_qid,
            "https://www.wikidata.org/wiki/Property:P3153",
            "P3153",
        ),
        (normalize_wikidata_qid, "https://wikidata.org/wiki/Property:P31", "P31"),
        # Query strings are stripped like fragments.
        (normalize_wikidata_qid, "https://www.wikidata.org/wiki/Q42?uselang=de", "Q42"),
        (normalize_gnd, "https://d-nb.info/gnd/4003233-9", "4003233-9"),
        (normalize_gnd, "gnd:118540258", "118540258"),
        (normalize_gnd, "118723860-x", "118723860-X"),
        (normalize_viaf, "https://viaf.org/viaf/54153165/", "54153165"),
        (normalize_viaf, "viaf:0054153165", "54153165"),
        (normalize_viaf, "VIAF/unknown", "VIAF/unknown"),
        # Unicode superscripts pass through instead of raising ValueError.
        (normalize_viaf, "²", "²"),
    ],
)
def test_normalize_identifiers(function, value, expected):
    assert function(value) == expected


def test_normalize_doi_strips_url_fragments_and_queries():
    assert normalize_doi("https://doi.org/10.1234/abc?utm_source=n") == "10.1234/abc"
    assert normalize_doi("https://doi.org/10.1234/abc#tab-summary") == "10.1234/abc"


def test_sanitize_url_and_headers():
    assert (
        sanitize_url("https://api.test/w?mailto=a@b.org&api_key=sec&token=tok")
        == "https://api.test/w?mailto=a@b.org&api_key=***&token=***"
    )
    assert (
        sanitize_url(
            "https://api.test/w?mailto=a@b.org&custom_cred=sec123",
            extra_params={"custom_cred"},
        )
        == "https://api.test/w?mailto=a@b.org&custom_cred=***"
    )
    redacted = sanitize_headers(
        {
            "Authorization": "Bearer abc",
            "X-Api-Key": "secret",
            "Cookie": "sid=xyz",
            "X-Custom-Pass": "s3cr3t",
            "User-Agent": "bibliofabric/0.6.0",
        },
        extra_headers={"x-custom-pass"},
    )
    assert redacted == {
        "Authorization": "***",
        "X-Api-Key": "***",
        "Cookie": "***",
        "X-Custom-Pass": "***",
        "User-Agent": "bibliofabric/0.6.0",
    }


def test_settings_constraints_and_user_agent(monkeypatch: pytest.MonkeyPatch):
    # BaseApiSettings has no env prefix, so any exported field name leaks in;
    # drop them all before reading defaults.
    for name in (
        "TIMEOUT",
        "CONNECT_TIMEOUT",
        "FOLLOW_REDIRECTS",
        "MAX_RETRIES",
        "MAX_RETRY_WAIT",
        "MAX_REQUESTS_PER_SECOND",
        "MAX_CONCURRENCY",
        "RATE_LIMITS",
        "USER_AGENT",
        "MAILTO",
    ):
        monkeypatch.delenv(name, raising=False)
    defaults = BaseApiSettings()
    assert defaults.follow_redirects is False
    assert defaults.connect_timeout is None
    assert (
        BaseApiSettings(connect_timeout=5.0, follow_redirects=True).connect_timeout
        == 5.0
    )
    assert (
        BaseApiSettings(user_agent="my-app/1.0").effective_user_agent() == "my-app/1.0"
    )
    ua = BaseApiSettings(mailto="dev@example.org").effective_user_agent()
    assert ua.startswith("bibliofabric/")
    assert "mailto:dev@example.org" in ua
    assert BaseApiSettings(rate_limits={"fast": None, "slow": 1.0}).rate_limits == {
        "fast": None,
        "slow": 1.0,
    }
    for invalid in (
        {"timeout": 0},
        {"timeout": float("inf")},
        {"connect_timeout": 0},
        {"connect_timeout": -1},
        {"connect_timeout": float("inf")},
        {"connect_timeout": float("nan")},
        {"max_retries": -1},
        {"max_retry_wait": -1},
        {"max_concurrency": 0},
        {"max_requests_per_second": 0},
        {"rate_limits": {"list": 0}},
        {"rate_limits": {"list": float("nan")}},
    ):
        with pytest.raises(PydanticValidationError):
            BaseApiSettings.model_validate(invalid)


def test_query_dialect_invariants():
    with pytest.raises(ConfigurationError):
        QueryDialect(page_size_param="size", max_page_size=0)
    with pytest.raises(ConfigurationError):
        QueryDialect(page_size_param="size", max_page_size=10, default_page_size=20)
    with pytest.raises(ConfigurationError):
        QueryDialect(
            page_size_param="size",
            max_page_size=10,
            default_page_size=5,
            iterate_page_size=11,
        )
    with pytest.raises(ConfigurationError):
        QueryDialect(
            page_size_param="size",
            max_page_size=10,
            default_page_size=5,
            count_page_size=-1,
        )
    with pytest.raises(ConfigurationError):
        QueryDialect(
            page_size_param="size", max_page_size=10, default_page_size=5, max_offset=0
        )
    with pytest.raises(ConfigurationError):
        QueryDialect(
            page_size_param="size",
            max_page_size=10,
            default_page_size=5,
            max_offset=-10,
        )
    assert (
        QueryDialect(
            page_size_param="size",
            max_page_size=10,
            default_page_size=5,
            count_page_size=0,
            max_offset=1000,
        ).max_offset
        == 1000
    )
    unpaged = QueryDialect(page_size_param=None, page_param=None)
    assert unpaged.page_size_param is None
    assert unpaged.page_param is None
