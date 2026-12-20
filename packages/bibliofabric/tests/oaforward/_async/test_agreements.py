"""Unit tests for bibliofabric.oaforward."""

from pathlib import Path

from bibliofabric.oaforward import (
    OAFORWARD_REGISTRY_URL,
    OaForwardClient,
    OaForwardSettings,
    iter_registry_rows,
)

SAMPLE_CSV = (
    b"Publisher,Country / Territory,Consortium / Institution,Start date,End date,"
    b"Labeling,Publicly available?,Agreement ID,Link to agreement page\n"
    b'European Respiratory Society,"Albania, Georgia",EIFL,1/1/2024,12/31/2026,'
    b"ERS Journals Agreement,Yes,ers2024eifl,"
    b"https://oaforward.org/community-resources/agreement-registry/ers2024eifl/\n"
    b",,,,,,,,\n"
)


def test_iter_registry_rows_skips_blank_lines():
    rows = list(iter_registry_rows(SAMPLE_CSV))
    assert len(rows) == 1
    assert rows[0].publisher == "European Respiratory Society"
    assert rows[0].agreement_id == "ers2024eifl"
    assert rows[0].consortium_institution == "EIFL"
    assert rows[0].publicly_available == "Yes"


async def test_fetch_list_and_download(httpx_mock, tmp_path: Path):
    httpx_mock.add_response(url=OAFORWARD_REGISTRY_URL, content=SAMPLE_CSV)
    httpx_mock.add_response(url=OAFORWARD_REGISTRY_URL, content=SAMPLE_CSV)
    settings = OaForwardSettings(_env_file=None, max_retries=0)
    async with OaForwardClient(settings=settings) as client:
        rows = await client.agreements.list()
        assert len(rows) == 1
        assert rows[0].agreement_id == "ers2024eifl"

        dest = tmp_path / "oaforward.csv"
        saved = await client.agreements.download(dest)
        assert saved == dest
        assert dest.read_bytes() == SAMPLE_CSV
