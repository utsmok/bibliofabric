"""The table models against verbatim published-CSV fixtures.

``index_head.csv`` is the header and four rows of the live Transformative
Agreement Index (fetched 2026-12-09, CRLF line endings kept).
``sheet_asme2025delft.csv`` and ``sheet_iwa2024eifl.csv`` are verbatim
agreement sheets (fetched 2026-12-09); the ASME sheet carries the
pandas-style ``Journal Name.0`` duplicate header column. The data is
published by cOAlition S under CC0
(https://journalcheckertool.org/transformative-agreements/).
"""

from bibliofabric.jct import (
    AgreementIndexEntry,
    AgreementSheetRow,
    iter_index_rows,
    iter_sheet_rows,
)

from .conftest import FIXTURES, load_bytes

INDEX_ROWS = 4
ASME_ROWS = 37


def test_index_fixture_parses_with_verbatim_fields():
    entries = list(iter_index_rows(load_bytes("index_head.csv"), AgreementIndexEntry))
    assert len(entries) == INDEX_ROWS
    first = entries[0]
    assert first.esac_id == "iwa2024eifl"
    assert first.relationship == ""
    assert first.end_date == "2026-12-31"
    assert first.ca_only == "yes"
    assert first.data_url.startswith("https://docs.google.com/spreadsheets/d/e/")
    assert first.last_reviewed == "2026-06-17"
    # An agreement with several relationship groups lists one row per group.
    caul = [entry for entry in entries if entry.esac_id == "sn2026caul"]
    assert [entry.relationship for entry in caul] == ["Hybrid & OA", "Nature"]
    assert caul[0].data_url != caul[1].data_url


def test_index_keeps_the_row_without_a_data_url():
    entries = list(iter_index_rows(load_bytes("index_head.csv"), AgreementIndexEntry))
    tubitak = [entry for entry in entries if entry.esac_id == "iop2026tubitak"]
    assert len(tubitak) == 1
    assert tubitak[0].data_url == ""


def test_suffixed_sheet_fixture_parses_as_the_plain_column():
    rows = list(
        iter_sheet_rows(load_bytes("sheet_asme2025delft.csv"), AgreementSheetRow)
    )
    assert len(rows) == ASME_ROWS
    first = rows[0]
    assert first.journal_name == "Applied Mechanics Reviews"
    assert first.issn_print == "0003-6900"
    assert first.issn_online == "2379-0407"
    assert first.journal_first_seen == "2026-05-06"
    assert first.journal_last_seen == ""
    assert first.institution_name == "TU Delft"
    assert first.ror_id == "https://ror.org/02e2c7k09"
    assert first.institution_first_seen == "2026-05-06"
    assert first.institution_last_seen == ""


def test_sheet_fixture_rows_outside_the_first_pair_are_journal_only():
    rows = list(
        iter_sheet_rows(load_bytes("sheet_asme2025delft.csv"), AgreementSheetRow)
    )
    second = rows[1]
    assert second.journal_name.startswith("ASCE-ASME Journal")
    assert second.institution_name == ""
    assert second.ror_id == ""
    # A quoted journal name with a comma survives the CSV parsing.
    assert "Part A: Sustainable and Renewable Energy" in rows[13].journal_name


def test_clean_sheet_fixture_round_trips_every_column():
    rows = list(iter_sheet_rows(load_bytes("sheet_iwa2024eifl.csv"), AgreementSheetRow))
    assert rows
    # Each row carries a journal half, an institution half, or both; the
    # iwa2024eifl sheet pairs its journals with the institutions on the
    # first rows and lists the remaining institutions with an empty
    # journal half.
    assert any(row.journal_name and row.institution_name for row in rows)
    assert any(row.institution_name and not row.journal_name for row in rows)
    with_ror = [row for row in rows if row.ror_id]
    assert with_ror
    for row in with_ror:
        assert row.ror_id.startswith("https://ror.org/")
        assert row.institution_name
    # The live sheets leave the print ISSN and both Last Seen dates
    # empty for most rows; this one leaves every print ISSN empty.
    assert not any(row.issn_print for row in rows)


def test_fixture_paths_exist_for_both_sheets():
    assert (FIXTURES / "index_head.csv").exists()
    assert (FIXTURES / "sheet_iwa2024eifl.csv").exists()
