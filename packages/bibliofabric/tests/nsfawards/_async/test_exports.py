"""The export listing, the download flow, and the export reader."""

from pathlib import Path

import pytest

from bibliofabric import NotFoundError
from bibliofabric.nsfawards import iter_export_awards

from ..conftest import load_fixture, load_zip

LIST = load_fixture("s3_list_files.json")


async def test_list_files(client, httpx_mock):
    httpx_mock.add_response(json=LIST)
    files = await client.exports.list_files()
    assert files.total_files == 3
    assert files.files[0].file_name == "1900.zip"
    assert files.files[0].size == 16767
    assert files.files[0].download_url.startswith(
        "https://nsf-01-prod-edw-awardsearch.s3.amazonaws.com/"
    )
    request = httpx_mock.get_requests()[-1]
    assert request.url.path == "/services/v2/s3/list-files"


async def test_download_streams_the_presigned_url(client, httpx_mock, tmp_path):
    httpx_mock.add_response(json=LIST)
    httpx_mock.add_response(content=load_zip("1960.zip"))
    dest = tmp_path / "exports" / "1960.zip"
    path = await client.exports.download("1960.zip", dest)
    assert path == dest
    assert dest.read_bytes() == load_zip("1960.zip")
    download = httpx_mock.get_requests()[-1]
    assert download.url.host == "nsf-01-prod-edw-awardsearch.s3.amazonaws.com"


async def test_download_unknown_name_raises(client, httpx_mock, tmp_path):
    httpx_mock.add_response(json=LIST)
    with pytest.raises(NotFoundError, match="not in the listing"):
        await client.exports.download("2050.zip", tmp_path / "2050.zip")


def test_iter_export_awards_reads_the_real_fixture():
    awards = list(
        iter_export_awards(Path(__file__).parents[1] / "fixtures" / "1960.zip")
    )
    assert len(awards) == 2
    award = awards[0]
    assert award.awd_id == "6000001"
    assert award.agcy_id == "NSF"
    assert award.awd_istr_txt == "Standard Grant"
    assert award.awd_eff_date is not None and award.awd_eff_date.year == 1960
    assert award.awd_amount == 125000.0
    assert award.inst is not None
    assert award.inst.inst_name == "University of California-Berkeley"
    assert award.inst.org_uei_num == "GS3YEVSS12N6"
    assert award.pi[0].pi_full_name == "Bart E Holm"
    assert award.pi[0].pi_start_date is not None
    assert award.pi[0].pi_start_date.year == 1960
    assert award.pgm_ele[0].pgm_ele_code == "723000"
    assert award.oblg_fy[0].fund_oblg_fiscal_yr == 1960
    assert award.pgm_ref is None
