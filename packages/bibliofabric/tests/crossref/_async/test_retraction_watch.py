"""Retraction Watch CSV loader: parsing and the streaming resource."""

import pytest

from bibliofabric import ValidationError
from bibliofabric.crossref import (
    RETRACTION_WATCH_CSV_URL,
    RETRACTION_WATCH_LABS_URL,
    CrossrefClient,
    RetractionWatchCsvReader,
    group_retractions_by_doi,
    iter_retraction_watch_rows,
    parse_retraction_watch,
)

from ..conftest import FIXTURES

SAMPLE_PATH = FIXTURES / "retraction_watch_sample.csv"


def sample_csv() -> str:
    """The trimmed real export sample."""
    return SAMPLE_PATH.read_text(encoding="utf-8")


COLUMNS = [
    "Record ID",
    "Title",
    "Subject",
    "Institution",
    "Journal",
    "Publisher",
    "Country",
    "Author",
    "URLS",
    "ArticleType",
    "RetractionDate",
    "RetractionDOI",
    "RetractionPubMedID",
    "OriginalPaperDate",
    "OriginalPaperDOI",
    "OriginalPaperPubMedID",
    "RetractionNature",
    "Reason",
    "Paywalled",
    "Notes",
]


def tiny_header() -> str:
    """The export header line as one CSV line."""
    return ",".join(f'"{name}"' if "," in name else name for name in COLUMNS) + "\n"


def tiny_row(**cells: str) -> str:
    """One synthetic data line with the full export column set."""
    values = [cells.get(name, "") for name in COLUMNS]
    return (
        ",".join(f'"{v}"' if "," in v or '"' in v or "\n" in v else v for v in values)
        + "\n"
    )


def tiny_csv(**cells: str) -> str:
    """One synthetic row with the full export header; blank cells stay empty."""
    return tiny_header() + tiny_row(**cells)


def rows_by_id(records) -> dict:
    """Index records by their Retraction Watch id."""
    return {record.record_id: record for record in records}


async def test_parse_parses_every_row_of_the_real_sample():
    records = list(iter_retraction_watch_rows(sample_csv()))
    assert len(records) == 12
    assert records[0].record_id == "75991"
    assert {record.record_id for record in records} == {
        "75991",
        "75941",
        "75720",
        "75717",
        "75539",
        "74821",
        "74627",
        "74441",
        "41794",
        "27315",
        "16405",
        "537",
    }


async def test_lists_split_on_semicolons_and_drop_empty_parts():
    by_id = rows_by_id(iter_retraction_watch_rows(sample_csv()))
    record = by_id["75941"]
    assert record.authors == [
        "Tuan-Mao Guo",
        "Yan-Li Xing",
        "Hai-Yun Zhu",
        "Lan Yang",
        "Guo-Xiong Liu",
        "Xi-Min Qiao",
    ]
    assert record.subjects[:2] == [
        "(BLS) Biology - Cellular",
        "(BLS) Biology - Molecular",
    ]
    assert record.article_types == ["Research Article"]
    assert record.urls == []
    star_trek = by_id["27315"]
    assert len(star_trek.urls) == 2
    assert star_trek.urls[0].startswith("http://retractionwatch.com/2021/03/31/")
    assert star_trek.article_types == ["Guideline"]


async def test_reasons_split_and_keep_minus_prefixes():
    by_id = rows_by_id(iter_retraction_watch_rows(sample_csv()))
    assert by_id["16405"].reasons == ["Copyright Claims"]
    assert by_id["75720"].reasons == [
        "Euphemisms for Plagiarism",
        "Investigation by Journal/Publisher",
        "Objections by Author(s)",
        "Plagiarism of/in Article",
    ]


async def test_dois_normalize_and_missing_cells_become_none():
    by_id = rows_by_id(iter_retraction_watch_rows(sample_csv()))
    record = by_id["75991"]
    assert record.retraction_doi == "10.1038/s41598-020-73064-6"
    # The export ships mixed-case DOI names; the model stores the bare
    # lower-case DOI.
    assert record.original_paper_doi == "10.1038/s41598-020-70391-6"
    assert record.retraction_pubmed_id == "33051469"
    assert record.original_paper_pubmed_id == "32788622"
    retracted = by_id["41794"]
    assert retracted.retraction_doi is None
    assert retracted.original_paper_doi == "10.1186/s13638-020-01680-x"
    bare = by_id["16405"]
    assert bare.retraction_doi is None
    assert bare.original_paper_doi is None
    assert bare.retraction_pubmed_id is None
    assert bare.original_paper_pubmed_id is None
    assert bare.notes is None


async def test_paywalled_maps_yes_no_and_other_cells_to_none():
    by_id = rows_by_id(iter_retraction_watch_rows(sample_csv()))
    assert by_id["74627"].paywalled is True
    assert by_id["75720"].paywalled is False


async def test_dates_and_nature_stay_as_exported_text():
    by_id = rows_by_id(iter_retraction_watch_rows(sample_csv()))
    record = by_id["75720"]
    assert record.retraction_date == "2/9/2026 0:00"
    assert record.original_paper_date == "10/6/2022 0:00"
    assert record.retraction_nature == "Retraction"
    assert by_id["74821"].retraction_nature == "Reinstatement"
    assert by_id["75941"].retraction_nature == "Expression of concern"
    assert by_id["75539"].retraction_nature == "Correction"


async def test_quoted_cells_survive_parsing():
    by_id = rows_by_id(iter_retraction_watch_rows(sample_csv()))
    record = by_id["537"]
    assert any(
        'Equipe 2 "Transfusion et maladies du globule rouge"' in part
        for part in record.institutions
    )
    notice = by_id["75539"]
    assert notice.notes == (
        "see also: https://pubpeer.com/publications/4DF28AF3021132FD66564FC0CD5B5B"
    )
    assert "date of retraction unknown" in by_id["74627"].notes


async def test_parse_reads_a_downloaded_file(tmp_path):
    path = tmp_path / "retraction_watch.csv"
    path.write_text(sample_csv(), encoding="utf-8")
    records = list(parse_retraction_watch(path))
    assert len(records) == 12
    assert records[-1].record_id == "537"


async def test_empty_payload_raises_a_clear_error():
    with pytest.raises(ValidationError, match="no header row"):
        list(iter_retraction_watch_rows(""))


async def test_changed_layout_names_the_missing_columns():
    with pytest.raises(ValidationError, match="missing required columns"):
        list(iter_retraction_watch_rows("Record ID,Title\n123,T"))


async def test_plus_prefixed_reasons_are_stripped():
    csv_text = tiny_csv(
        **{"Record ID": "1", "Reason": "+Copyright Claims;+Plagiarism of/in Article;"}
    )
    (record,) = list(iter_retraction_watch_rows(csv_text))
    assert record.reasons == ["Copyright Claims", "Plagiarism of/in Article"]


async def test_crlf_and_bom_are_tolerated():
    csv_text = tiny_csv(**{"Record ID": "1", "Reason": "Error in Text;"})
    crlf = csv_text.replace("\n", "\r\n")
    (record,) = list(iter_retraction_watch_rows("﻿" + crlf))
    assert record.record_id == "1"


async def test_resolver_prefixed_and_uppercase_dois_normalize():
    csv_text = tiny_csv(
        **{
            "Record ID": "1",
            "RetractionDOI": "https://doi.org/10.1002/ABC.123",
            "OriginalPaperDOI": "10.1002/DEF.456",
        }
    )
    (record,) = list(iter_retraction_watch_rows(csv_text))
    assert record.retraction_doi == "10.1002/abc.123"
    assert record.original_paper_doi == "10.1002/def.456"


async def test_group_by_original_doi_buckets_the_sample():
    records = list(iter_retraction_watch_rows(sample_csv()))
    grouped = group_retractions_by_doi(records)
    assert grouped["10.1016/j.earlhumdev.2020.104996"][0].record_id == "27315"
    assert grouped[None], "the rows without an original DOI stay under None"
    assert sum(len(bucket) for bucket in grouped.values()) == len(records)


async def test_group_merges_case_variants_of_one_doi_in_order():
    csv_text = (
        tiny_header()
        + tiny_row(**{"Record ID": "1", "OriginalPaperDOI": "10.1002/abc.123"})
        + tiny_row(**{"Record ID": "2", "OriginalPaperDOI": "10.1002/ABC.123"})
        + tiny_row(**{"Record ID": "3"})
    )
    grouped = group_retractions_by_doi(iter_retraction_watch_rows(csv_text))
    assert [r.record_id for r in grouped["10.1002/abc.123"]] == ["1", "2"]
    assert [r.record_id for r in grouped[None]] == ["3"]


async def test_records_reassemble_across_chunk_boundaries():
    # One quoted notes cell carries an embedded newline; feeding the CSV
    # in 7-character pieces must still produce one clean record per row.
    whole = (
        tiny_header()
        + tiny_row(**{"Record ID": "1", "Notes": "first line\nsecond line"})
        + tiny_row(**{"Record ID": "2", "Notes": "plain"})
    )
    records = list(
        iter_retraction_watch_rows(whole[i : i + 7] for i in range(0, len(whole), 7))
    )
    assert [record.record_id for record in records] == ["1", "2"]
    assert records[0].notes == "first line\nsecond line"
    assert records[1].notes == "plain"


async def test_incremental_reader_reports_records_as_they_complete():
    reader = RetractionWatchCsvReader()
    one = tiny_csv(**{"Record ID": "1", "Reason": "Error in Text;"})
    cut = len(one) - 3  # split inside the trailing blank cells of the row
    assert reader.feed(one[:cut]) == []
    first = reader.feed(one[cut:])
    assert [record.record_id for record in first] == ["1"]
    second = reader.feed(tiny_row(**{"Record ID": "2", "Reason": "Copyright Claims;"}))
    assert [record.record_id for record in second] == ["2"]
    assert reader.close() == []


async def test_resource_streams_rows_through_the_client(httpx_mock, client):
    # Cross-origin requests omit the client's mailto auth query parameter.
    httpx_mock.add_response(url=RETRACTION_WATCH_CSV_URL, content=sample_csv().encode())
    records = [record async for record in client.retraction_watch.iter_rows()]
    request = httpx_mock.get_requests()[0]
    assert str(request.url) == RETRACTION_WATCH_CSV_URL
    assert "mailto" not in request.url.params
    assert len(records) == 12
    assert records[0].record_id == "75991"
    assert records[-1].record_id == "537"


async def test_resource_downloads_to_a_path_for_reuse(httpx_mock, client, tmp_path):
    httpx_mock.add_response(url=RETRACTION_WATCH_CSV_URL, content=sample_csv().encode())
    dest = tmp_path / "data" / "retraction_watch.csv"
    landed = await client.retraction_watch.download(dest)
    assert landed == dest
    assert "mailto" not in httpx_mock.get_requests()[0].url.params
    assert dest.read_text(encoding="utf-8") == sample_csv()
    assert len(list(parse_retraction_watch(dest))) == 12


async def test_resource_accepts_an_alternate_url(httpx_mock, client):
    httpx_mock.add_response(
        url=RETRACTION_WATCH_LABS_URL, content=sample_csv().encode()
    )
    records = [
        record
        async for record in client.retraction_watch.iter_rows(
            url=RETRACTION_WATCH_LABS_URL
        )
    ]
    assert str(httpx_mock.get_requests()[0].url) == RETRACTION_WATCH_LABS_URL
    assert len(records) == 12


async def test_plus_token_is_not_sent_to_retraction_watch_host(
    httpx_mock, settings, tmp_path
):
    httpx_mock.add_response(
        url=RETRACTION_WATCH_CSV_URL,
        content=sample_csv().encode(),
        is_reusable=True,
    )
    async with CrossrefClient(settings=settings, plus_token="TEST-MARKER-TOKEN") as c:
        records = [record async for record in c.retraction_watch.iter_rows()]
        assert len(records) == 12
        await c.retraction_watch.download(tmp_path / "rw.csv")
    requests = httpx_mock.get_requests()
    assert len(requests) == 2
    for req in requests:
        assert "crossref-api-key" not in req.headers
