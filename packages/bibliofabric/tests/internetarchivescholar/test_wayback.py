"""Wayback capture URLs and the fatcat legacy ident: pure helpers, no I/O."""

from datetime import UTC, datetime

import pytest

from bibliofabric import ConfigurationError
from bibliofabric.internetarchivescholar import (
    InternetArchiveScholarSettings,
    capture_time,
    legacy_ident,
    parse_capture,
    raw_capture_url,
)

WAYBACK = "https://web.archive.org/web/20171112043533/https://core.ac.uk/download/pdf/12211618.pdf"


@pytest.mark.parametrize(
    ("url", "raw"),
    [
        (WAYBACK, WAYBACK.replace("20171112043533/", "20171112043533id_/")),
        (
            "https://web.archive.org/web/20250702210425id_/https://x.org/esm.pdf",
            "https://web.archive.org/web/20250702210425id_/https://x.org/esm.pdf",
        ),
        (
            "http://web.archive.org/web/2020if_/http://a.org/x.pdf",
            "http://web.archive.org/web/2020id_/http://a.org/x.pdf",
        ),
        (
            "https://example.org/20171112043533/https://core.ac.uk/x.pdf",
            "https://example.org/20171112043533/https://core.ac.uk/x.pdf",
        ),
        ("", ""),
    ],
)
def test_only_a_wayback_capture_is_rewritten_to_its_raw_form(url, raw):
    assert raw_capture_url(url) == raw


def test_a_capture_splits_into_timestamp_and_original_url():
    assert parse_capture(WAYBACK) == (
        "20171112043533",
        "https://core.ac.uk/download/pdf/12211618.pdf",
    )
    assert parse_capture("https://web.archive.org/web/2017/http://a.org/x.pdf") == (
        "2017",
        "http://a.org/x.pdf",
    )
    assert parse_capture("https://example.org/x.pdf") is None
    assert capture_time("20171112043533") == datetime(
        2017, 11, 12, 4, 35, 33, tzinfo=UTC
    )
    assert capture_time("2017") == datetime(2017, 1, 1, tzinfo=UTC)
    assert capture_time("abc") is None and capture_time("201") is None
    assert capture_time("20171301000000") is None


def test_a_legacy_ident_is_the_base32_of_the_uuid():
    assert (
        legacy_ident("1d098d53-3569-444e-ab73-830938bd1cb1")
        == "duey2uzvnfce5k3tqmetrpi4we"
    )
    assert (
        legacy_ident(" 1D098D53-3569-444E-AB73-830938BD1CB1 ")
        == "duey2uzvnfce5k3tqmetrpi4we"
    )
    with pytest.raises(ConfigurationError, match="needs a uuid"):
        legacy_ident("duey2uzvnfce5k3tqmetrpi4we")


def test_the_wayback_class_defaults_to_one_request_every_eight_seconds():
    settings = InternetArchiveScholarSettings(
        _env_file=None, mailto=None, user_agent=None
    )
    assert settings.max_requests_per_second == 1.0
    assert settings.max_concurrency == 2
    assert settings.rate_limits == {"wayback": 0.125}
