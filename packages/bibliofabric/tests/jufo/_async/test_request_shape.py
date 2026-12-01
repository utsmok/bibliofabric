"""Outgoing request shape: paths, params, guards, and the one-page cap."""

import pytest

from bibliofabric.exceptions import ConfigurationError, NotFoundError
from bibliofabric.jufo import (
    Channel,
    ChannelFilters,
    ChannelHit,
    ConferenceFilters,
    JufoSettings,
)

from ..conftest import BASE_URL, channel, load_fixture

JOURNAL = channel()
CONFERENCE = load_fixture("channel_conference.json")
HITS_ISSN = load_fixture("hits_issn.json")
HITS_NAME = load_fixture("hits_name.json")


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


def last_params(httpx_mock) -> dict[str, str]:
    return dict(last_request(httpx_mock).url.params)


async def test_get_uses_kanava_path_and_accepts_json(client, httpx_mock):
    httpx_mock.add_response(json=[JOURNAL])
    record = await client.channels.get("64592")
    assert record.jufo_id == "64592"
    request = last_request(httpx_mock)
    assert request.url.path == "/v1.1/kanava/64592"
    assert request.headers["accept"] == "application/json"


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        ("64592", "64592"),
        (64592, "64592"),
        (f"{BASE_URL}/kanava/64592", "64592"),
    ],
)
async def test_get_accepts_id_forms(client, httpx_mock, given, expected):
    """The digits, the int, and the record URL of a hit all address one channel."""
    httpx_mock.add_response(json=[JOURNAL])
    record = await client.channels.get(given)
    assert record.jufo_id == "64592"
    assert last_request(httpx_mock).url.path == f"/v1.1/kanava/{expected}"


async def test_get_rejects_a_non_numeric_id(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="not a JUFO id"):
        await client.channels.get("oxford-journal")
    assert not httpx_mock.get_requests()


async def test_get_raises_not_found_on_empty_answer(client, httpx_mock):
    """A missing channel answers HTTP 200 with an empty array."""
    httpx_mock.add_response(json=[])
    with pytest.raises(NotFoundError):
        await client.channels.get("999999999")
    assert last_request(httpx_mock).url.path == "/v1.1/kanava/999999999"


async def test_get_raises_not_found_on_404(client, httpx_mock):
    httpx_mock.add_response(status_code=404)
    with pytest.raises(NotFoundError):
        await client.channels.get("999999999")


async def test_exists_uses_get(client, httpx_mock):
    """HEAD cannot see the empty-array answer, so exists() reads the body."""
    httpx_mock.add_response(json=[JOURNAL])
    assert await client.channels.exists("64592") is True
    httpx_mock.add_response(json=[])
    assert await client.channels.exists("999999999") is False
    assert [r.method for r in httpx_mock.get_requests()] == ["GET", "GET"]


async def test_search_sends_name_and_type_params(client, httpx_mock):
    httpx_mock.add_response(json=HITS_NAME)
    page = await client.journals.search(query="artificial intelligence")
    assert len(page.results) == len(HITS_NAME)
    assert page.total is None
    assert page.next_cursor is None
    assert last_request(httpx_mock).url.path == "/v1.1/etsi.php"
    assert last_params(httpx_mock) == {
        "nimi": "artificial intelligence",
        "tyyppi": "1",
    }


async def test_by_issn_sends_hyphenated_issn(client, httpx_mock):
    httpx_mock.add_response(json=HITS_ISSN)
    hits = await client.journals.by_issn(
        "https://portal.issn.org/resource/ISSN/02625253"
    )
    assert hits[0].jufo_id == "64592"
    assert last_params(httpx_mock) == {"issn": "0262-5253", "tyyppi": "1"}


async def test_by_isbn_prefix_sends_isbn_param(client, httpx_mock):
    httpx_mock.add_response(json=[])
    hits = await client.book_publishers.by_isbn_prefix("978-87-7496")
    assert hits == []
    assert last_params(httpx_mock) == {"isbn": "978-87-7496", "tyyppi": "2"}


async def test_conference_lookups_send_their_params(client, httpx_mock):
    httpx_mock.add_response(json=[])
    await client.conferences.by_abbreviation("SIGCOMM")
    assert last_params(httpx_mock) == {"lyhenne": "SIGCOMM", "tyyppi": "3"}
    httpx_mock.add_response(json=[])
    await client.conferences.by_issn("0262-5253")
    assert last_params(httpx_mock) == {"issn": "0262-5253", "tyyppi": "3"}


async def test_channels_search_supports_the_type_filter(client, httpx_mock):
    httpx_mock.add_response(json=[])
    await client.channels.search(ChannelFilters(isbn_prefix="978-87", channel_type=2))
    assert last_params(httpx_mock) == {"isbn": "978-87", "tyyppi": "2"}


async def test_conference_filter_model_serializes_aliases(client, httpx_mock):
    httpx_mock.add_response(json=[])
    await client.channels.search(
        ConferenceFilters(issn="0262-5253", abbreviation="AAAI")
    )
    assert last_params(httpx_mock) == {"issn": "0262-5253", "lyhenne": "AAAI"}


@pytest.mark.parametrize(
    ("kwargs", "fragment"),
    [
        ({"query": "oxford", "sort": "name"}, "does not support sorting"),
        ({"query": "oxford", "select": ["Name"]}, "does not support field selection"),
        ({"query": "oxford", "cursor": "x"}, "does not support cursor paging"),
        ({"query": "oxford", "page_size": 50}, "does not support page_size"),
        ({"query": "oxford", "page": 2}, "does not support page/offset paging"),
    ],
)
async def test_unsupported_options_raise_without_request(
    client, httpx_mock, kwargs, fragment
):
    with pytest.raises(ConfigurationError, match=fragment):
        await client.journals.search(**kwargs)
    assert not httpx_mock.get_requests()


@pytest.mark.parametrize(
    ("call", "error_fragment"),
    [
        (lambda c: c.journals.search(), "needs at least one search criterion"),
        (lambda c: c.channels.search(), "needs at least one search criterion"),
        (lambda c: c.journals.search(query="   "), "non-empty name fragment"),
        (lambda c: c.journals.by_issn("1234-5678"), "not a usable ISSN"),
        (lambda c: c.journals.search({"issn": "abcd-efgh"}), "not a usable ISSN"),
        (
            lambda c: c.book_publishers.by_isbn_prefix("978877496"),
            "not a usable ISBN prefix",
        ),
        (
            lambda c: c.conferences.by_abbreviation("SIG COMM!"),
            "not a usable conference",
        ),
        (lambda c: c.channels.search({"bogus": 1}), "unknown search criteria"),
        (lambda c: c.channels.search(ChannelFilters(nope="x")), "Extra inputs"),
        (lambda c: c.channels.search({"nimi": "   "}), "non-empty name fragment"),
        (
            lambda c: c.channels.search({"nimi": "oxford", "tyyppi": "9"}),
            "not a valid JUFO channel type",
        ),
        (
            lambda c: c.journals.search({"nimi": "oxford", "tyyppi": "2"}),
            "cannot be overridden",
        ),
    ],
)
async def test_guards_raise_before_a_request(client, httpx_mock, call, error_fragment):
    """A criterion-free search would dump the whole database upstream."""
    with pytest.raises((ConfigurationError, ValueError), match=error_fragment):
        await call(client)
    assert not httpx_mock.get_requests()


async def test_iterate_stops_after_one_page(client, httpx_mock):
    """The route pages no results; iteration yields one capped page once."""
    httpx_mock.add_response(json=HITS_NAME)
    hits = [
        hit async for hit in client.journals.iterate(query="artificial intelligence")
    ]
    assert len(hits) == len(HITS_NAME)
    assert len(httpx_mock.get_requests()) == 1


async def test_first_works_without_a_page_size_parameter(client, httpx_mock):
    """The dialect has no page-size parameter; the core default would raise."""
    httpx_mock.add_response(json=HITS_ISSN)
    httpx_mock.add_response(json=HITS_NAME)
    hit = await client.journals.first(query="oxford")
    assert isinstance(hit, ChannelHit)
    assert hit.jufo_id == "64592"
    record = await client.channels.first(query="oxford")
    assert isinstance(record, Channel)
    assert record.jufo_id == HITS_NAME[0]["Jufo_ID"]
    assert len(httpx_mock.get_requests()) == 2
    assert all("page_size" not in r.url.params for r in httpx_mock.get_requests())


async def test_count_is_disabled(client):
    with pytest.raises(ConfigurationError, match="count"):
        await client.journals.count(query="oxford")


async def test_type_resources_have_no_single_channel_access(client):
    with pytest.raises(ConfigurationError, match="client.channels.get"):
        await client.journals.get("64592")
    with pytest.raises(ConfigurationError, match="client.channels.exists"):
        await client.journals.exists("64592")


async def test_batch_get_is_disabled(client):
    with pytest.raises(ConfigurationError, match="disabled"):
        await client.journals.batch_get(["64592"])


async def test_channels_search_url_stays_etsi(client, httpx_mock):
    """The single-channel route of the channels resource only affects get()."""
    httpx_mock.add_response(json=HITS_ISSN)
    await client.channels.search({"issn": "0262-5253"})
    assert last_request(httpx_mock).url.path == "/v1.1/etsi.php"


def test_settings_environment_prefix(monkeypatch):
    monkeypatch.setenv("JUFO_MAX_REQUESTS_PER_SECOND", "1.5")
    explicit = JufoSettings(_env_file=None)
    assert explicit.max_requests_per_second == 1.5
