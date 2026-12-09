"""The published-CSV readers: header quirks, padding, and loud failures.

These tests need no HTTP; they feed bytes and strings straight into the
readers. The payloads are synthetic except where a docstring says the
shape comes from a real fixture.
"""

import pytest

from bibliofabric import ValidationError
from bibliofabric.jct import (
    AgreementIndexEntry,
    AgreementSheetRow,
    iter_index_rows,
    iter_sheet_rows,
)
from bibliofabric.jct.sheet_csv import _normalise_suffixed_header

from .conftest import load_bytes

HEADER = "ESAC ID,Relationship,End Date,C/A Only,Data URL,Last Reviewed"


def test_missing_required_columns_raise_and_name_them():
    data = "ESAC ID,Relationship,End Date,C/A Only,Last Reviewed\nx,,2026-12-31,yes,2026-06-17\n"
    with pytest.raises(ValidationError, match="missing required columns.*Data URL"):
        list(iter_index_rows(data, AgreementIndexEntry))


def test_relationship_column_is_optional():
    data = (
        "ESAC ID,End Date,C/A Only,Data URL,Last Reviewed\n"
        "x,,2026-12-31,https://example.org/sheet,2026-06-17\n"
    )
    (entry,) = list(iter_index_rows(data, AgreementIndexEntry))
    assert entry.esac_id == "x"
    assert entry.relationship == ""
    assert entry.data_url == "https://example.org/sheet"


def test_bytes_and_string_input_agree():
    verbatim = load_bytes("index_head.csv")
    from_bytes = list(iter_index_rows(verbatim, AgreementIndexEntry))
    from_text = list(iter_index_rows(verbatim.decode(), AgreementIndexEntry))
    assert from_bytes == from_text


def test_a_bom_prefixed_payload_parses():
    verbatim = load_bytes("index_head.csv")
    entries = list(iter_index_rows(b"\xef\xbb\xbf" + verbatim, AgreementIndexEntry))
    assert entries[0].esac_id == "iwa2024eifl"


def test_undecodable_bytes_are_replaced_and_still_parse():
    """A stray non-UTF-8 byte becomes U+FFFD, the way the harvest decodes."""
    data = (
        "ESAC ID,Relationship,End Date,C/A Only,Data URL,Last Reviewed\n"
        "iwa2024eifl,,2026-12-31,yes,https://example.org/s,2026-06-17\n"
    )
    damaged = data.encode().replace(b"iwa", b"iw\xff", 1)
    (entry,) = list(iter_index_rows(damaged, AgreementIndexEntry))
    assert entry.esac_id == "iw\ufffd2024eifl"


def test_short_rows_are_padded_and_long_rows_are_cut():
    data = (
        "ESAC ID,Relationship,End Date,C/A Only,Data URL,Last Reviewed\n"
        "shortrow\n"
        "longrow,rel,2026-12-31,yes,https://example.org/s,2026-06-17,extra,more\n"
    )
    short, long_row = list(iter_index_rows(data, AgreementIndexEntry))
    assert short.esac_id == "shortrow"
    assert short.end_date == ""
    assert long_row.esac_id == "longrow"
    assert long_row.last_reviewed == "2026-06-17"


def test_fully_empty_rows_are_skipped():
    data = (
        f"{HEADER}\n"
        "iwa2024eifl,,2026-12-31,yes,https://example.org/s,2026-06-17\n"
        ",,,,\n"
        ",,,\n"
    )
    entries = list(iter_index_rows(data, AgreementIndexEntry))
    assert [entry.esac_id for entry in entries] == ["iwa2024eifl"]


def test_an_empty_payload_raises():
    with pytest.raises(ValidationError, match="no header row"):
        list(iter_index_rows(b"", AgreementIndexEntry))


def test_an_html_error_page_raises_on_the_missing_columns():
    html = (
        b"<html><head><title>Error 404 (Not Found)!!1</title></head>"
        b"<body><p>We're sorry but the sheet is gone.</p></body></html>\n"
    )
    with pytest.raises(ValidationError, match="missing required columns"):
        list(iter_sheet_rows(html, AgreementSheetRow))


def test_normalise_suffixed_header_leaves_exact_columns_alone():
    header = ["Journal Name", "Journal Name.0", "ISSN (Print)"]
    assert _normalise_suffixed_header(header, frozenset({"Journal Name"})) == header


def test_normalise_suffixed_header_fills_the_plain_column():
    header = ["Journal Name.0", "ISSN (Print)", "ISSN (Online)"]
    renamed = _normalise_suffixed_header(
        header, frozenset({"Journal Name", "ISSN (Print)"})
    )
    assert renamed == ["Journal Name", "ISSN (Print)", "ISSN (Online)"]


def test_normalise_suffixed_header_ignores_unknown_suffixes():
    header = ["Journal Note.0", "ISSN (Print)"]
    assert (
        _normalise_suffixed_header(header, frozenset({"Journal Name", "ISSN (Print)"}))
        == header
    )


def test_sheet_rows_validate_against_the_nine_columns():
    data = (
        "Journal Name,ISSN (Print),ISSN (Online),Journal First Seen,"
        "Journal Last Seen,Institution Name,ROR ID,Institution First Seen,"
        "Institution Last Seen\n"
        "Journal of Examples,1234-5678,2345-6789,2026-05-06,,TU Delft,"
        "https://ror.org/02e2c7k09,2026-05-06,\n"
    )
    (row,) = list(iter_sheet_rows(data, AgreementSheetRow))
    assert row.journal_name == "Journal of Examples"
    assert row.institution_last_seen == ""


def test_a_short_sheet_row_pads_into_the_renamed_column():
    """The shape of the real ``asme2025delft`` sheet: a one-cell row under
    a ``Journal Name.0`` header lands in ``journal_name``."""
    data = (
        "Journal Name.0,ISSN (Print),ISSN (Online),Journal First Seen,"
        "Journal Last Seen,Institution Name,ROR ID,Institution First Seen,"
        "Institution Last Seen\n"
        "Only a journal\n"
    )
    (row,) = list(iter_sheet_rows(data, AgreementSheetRow))
    assert row.journal_name == "Only a journal"
    assert row.issn_print == ""
    assert row.institution_name == ""
