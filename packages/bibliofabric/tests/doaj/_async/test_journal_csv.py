"""The public journal CSV export: redirect-following download and row reader.

The committed fixture ``doaj_journalcsv_first40.csv`` holds the header row
and the first 40 journal rows of the real public export
``https://doaj.org/csv`` (23,702 journal rows, downloaded 2026-12-04), and
the download test serves those bytes verbatim. The other tests keep
synthetic bodies because they cover transport and parsing behavior the
real export does not exercise (an error response, an empty file, and
ragged rows shorter or longer than the header).
"""

import pytest

from bibliofabric import APIError
from bibliofabric.doaj import (
    DOAJ_JOURNAL_CSV_URL,
    JournalCsvRow,
    iter_journal_csv,
    iter_journal_csv_rows,
)

from ..conftest import FIXTURES

S3_URL = "https://doaj-live-journal-csv.s3.amazonaws.com/doaj_journalcsv.csv"
CSV_FIXTURE = FIXTURES / "doaj_journalcsv_first40.csv"

CSV_BODY = (
    "\ufeffJournal title,Journal ISSN (print version),Journal EISSN (online version)\r\n"
    'PLOS ONE,,1932-6203\r\n"Journal, with comma",1234-5678,\r\n'
).encode()

RAGGED_BODY = (
    "\ufeffJournal title,Journal ISSN (print version),Journal EISSN (online version)\r\n"
    "Short row\r\nExtra,title,1234-5678,surplus\r\n"
).encode()


async def test_download_csv_follows_the_redirect_and_reads_rows(
    client, httpx_mock, tmp_path
):
    fixture = CSV_FIXTURE.read_bytes()
    httpx_mock.add_response(
        url=DOAJ_JOURNAL_CSV_URL, status_code=307, headers={"Location": S3_URL}
    )
    httpx_mock.add_response(url=S3_URL, content=fixture)
    path = await client.journals.download_csv(tmp_path / "nested" / "journals.csv")
    assert path.read_bytes() == fixture
    rows = list(iter_journal_csv(path))
    assert len(rows) == 40
    first, second = rows[0], rows[1]
    assert (
        first["Journal title"]
        == "International Journal of Applied Science and Engineering"
    )
    assert first["Journal ISSN (print version)"] == "1727-2394"
    assert first["Journal EISSN (online version)"] == "1727-7841"
    assert first["Alternative title"] == ""
    assert second["Keywords"] == "veterinary, veterinary medicine"
    assert (
        second["Languages in which the journal accepts manuscripts"]
        == "English, Persian"
    )
    assert second["Country of publisher"] == "Iran, Islamic Republic of"


async def test_download_csv_sends_a_csv_accept_header(client, httpx_mock, tmp_path):
    httpx_mock.add_response(url=DOAJ_JOURNAL_CSV_URL, content=CSV_BODY)
    path = await client.journals.download_csv(tmp_path / "journals.csv")
    assert path.exists()
    download = httpx_mock.get_requests()[-1]
    assert download.url.path == "/csv"
    assert download.headers["accept"] == "text/csv, */*"


async def test_download_csv_raises_on_http_errors(client, httpx_mock, tmp_path):
    httpx_mock.add_response(url=DOAJ_JOURNAL_CSV_URL, status_code=503)
    with pytest.raises(APIError):
        await client.journals.download_csv(tmp_path / "journals.csv")
    assert not (tmp_path / "journals.csv").exists()


def test_iter_journal_csv_reads_an_empty_file(tmp_path):
    path = tmp_path / "empty.csv"
    path.write_bytes(b"")
    assert list(iter_journal_csv(path)) == []


def test_iter_journal_csv_never_yields_none_cells_for_ragged_rows(tmp_path):
    path = tmp_path / "ragged.csv"
    path.write_bytes(RAGGED_BODY)
    short, extra = list(iter_journal_csv(path))
    assert short == {
        "Journal title": "Short row",
        "Journal ISSN (print version)": "",
        "Journal EISSN (online version)": "",
    }
    assert extra == {
        "Journal title": "Extra",
        "Journal ISSN (print version)": "title",
        "Journal EISSN (online version)": "1234-5678",
    }
    for row in (short, extra):
        assert None not in row
        assert None not in row.values()


def test_iter_journal_csv_rows_parses_fixture_and_new_fields():
    rows = list(iter_journal_csv_rows(CSV_FIXTURE))
    assert len(rows) == 40
    assert all(isinstance(row, JournalCsvRow) for row in rows)

    first, second = rows[0], rows[1]
    assert first.title == "International Journal of Applied Science and Engineering"
    assert first.issn == "1727-2394"
    assert first.eissn == "1727-7841"
    assert first.alternative_title is None
    assert first.publisher == "Chaoyang University of Technology"
    assert first.license == "CC BY"
    assert first.apc is True
    assert first.complies_with_doaj_oa is True
    assert first.subscribe_to_open is False
    assert first.mirror_journal is False
    assert first.open_journals_collective is False
    assert first.last_full_review_date == "2022-07-20"
    assert first.number_of_article_records == 19

    assert second.country_of_publisher == "Iran, Islamic Republic of"
    assert second.subscribe_to_open is False
    assert second.mirror_journal is False
    assert second.open_journals_collective is False
    assert second.last_full_review_date == "2020-08-11"
    assert second.number_of_article_records == 0
    assert all(row.last_full_review_date is not None for row in rows)
    assert first.model_extra is not None
    assert "LCC Codes" in first.model_extra


def test_journal_csv_row_parses_yes_and_blank_booleans():
    row = JournalCsvRow.model_validate(
        {
            "Journal title": "Example S2O Journal",
            "Subscribe to Open": "Yes",
            "Mirror Journal": "",
            "Open Journals Collective": "Yes",
            "Last Full Review Date": "",
            "Number of Article Records": "",
        }
    )
    assert row.subscribe_to_open is True
    assert row.mirror_journal is None
    assert row.open_journals_collective is True
    assert row.last_full_review_date is None
    assert row.number_of_article_records is None
