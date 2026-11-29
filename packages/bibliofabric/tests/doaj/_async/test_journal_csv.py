"""The public journal CSV export: redirect-following download and row reader."""

import pytest

from bibliofabric.doaj import DOAJ_JOURNAL_CSV_URL, iter_journal_csv
from bibliofabric.exceptions import APIError

S3_URL = "https://doaj-live-journal-csv.s3.amazonaws.com/doaj_journalcsv.csv"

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
    httpx_mock.add_response(
        url=DOAJ_JOURNAL_CSV_URL, status_code=307, headers={"Location": S3_URL}
    )
    httpx_mock.add_response(url=S3_URL, content=CSV_BODY)
    path = await client.journals.download_csv(tmp_path / "nested" / "journals.csv")
    assert path.read_bytes() == CSV_BODY
    rows = list(iter_journal_csv(path))
    assert rows == [
        {
            "Journal title": "PLOS ONE",
            "Journal ISSN (print version)": "",
            "Journal EISSN (online version)": "1932-6203",
        },
        {
            "Journal title": "Journal, with comma",
            "Journal ISSN (print version)": "1234-5678",
            "Journal EISSN (online version)": "",
        },
    ]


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
