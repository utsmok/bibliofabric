"""Reading the five harvest CSVs out of a downloaded release zip."""

import zipfile
from pathlib import Path

import pytest

from bibliofabric.exceptions import APIError, ConfigurationError
from bibliofabric.openapc import RELEASE_FILES, OpenapcRelease, ReleaseArchive

from .conftest import write_release_zip


@pytest.fixture
def archive_path(tmp_path: Path) -> Path:
    return write_release_zip(tmp_path / "release.zip")


def test_member_names_anchor_on_the_data_directory(archive_path: Path):
    with ReleaseArchive(archive_path) as archive:
        for entity, relative in RELEASE_FILES.items():
            assert archive.member_name(entity).endswith(f"/data/{relative}")
        assert archive.member_name("apc_de").startswith("OpenAPC-openapc-de-test/")


def test_unknown_entity_is_rejected_before_any_read(archive_path: Path):
    with (
        ReleaseArchive(archive_path) as archive,
        pytest.raises(ConfigurationError, match="apc_de"),
    ):
        archive.member_name("ta")


def test_file_bytes_hold_one_csv(archive_path: Path):
    with ReleaseArchive(archive_path) as archive:
        raw = archive.file_bytes("bpc")
    assert raw.startswith(b"institution,period,euro,doi,backlist_oa")


def test_iter_rows_keeps_the_openapc_cells_verbatim(archive_path: Path):
    with ReleaseArchive(archive_path) as archive:
        rows = list(archive.iter_rows("apc_de"))
    assert len(rows) == 2
    assert rows[0]["institution"] == "Universität Bielefeld"
    assert rows[0]["issn_l"] == "2169-3536"
    assert rows[0]["license_ref"] == "NA"
    assert rows[0]["euro"] == "250.0"


def test_iter_rows_pads_short_rows_and_drops_extra_cells(archive_path: Path):
    with ReleaseArchive(archive_path) as archive:
        rows = list(archive.iter_rows("bpc"))
    short = rows[1]
    assert len(short) == 13
    assert short["doi"] == "10.9999/short"
    assert short["backlist_oa"] == "TRUE"
    assert short["publisher"] == "NA"
    assert short["book_title"] == "NA"
    assert short["isbn"] == ""


def test_iter_rows_of_an_empty_file_yields_nothing(tmp_path: Path):
    path = tmp_path / "empty.zip"
    headerless = {name: "" for name in RELEASE_FILES.values()}
    headerless["README.md"] = "# openapc-de\n"
    with zipfile.ZipFile(path, "w") as archive:
        for name, body in headerless.items():
            archive.writestr(f"OpenAPC-openapc-de-test/data/{name}", body)
    with ReleaseArchive(path) as release_archive:
        assert list(release_archive.iter_rows("bpc")) == []


def test_a_missing_csv_fails_at_open_time(tmp_path: Path):
    path = tmp_path / "incomplete.zip"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("OpenAPC-openapc-de-test/data/apc_de.csv", "institution\n")
    with pytest.raises(APIError, match="bpc.csv"):
        ReleaseArchive(path)


def test_an_ambiguous_layout_fails_at_open_time(tmp_path: Path):
    path = tmp_path / "ambiguous.zip"
    with zipfile.ZipFile(path, "w") as archive:
        for root in ("OpenAPC-openapc-de-a", "OpenAPC-openapc-de-b"):
            archive.writestr(f"{root}/data/bpc.csv", "institution\n")
    with pytest.raises(APIError, match="bpc.csv"):
        ReleaseArchive(path)


def test_an_empty_archive_fails_at_open_time(tmp_path: Path):
    path = tmp_path / "empty.zip"
    with zipfile.ZipFile(path, "w"):
        pass
    with pytest.raises(APIError, match="holds no files"):
        ReleaseArchive(path)


def test_the_archive_carries_the_release_that_produced_it(archive_path: Path):
    release = OpenapcRelease(record_id=24979400, version="v5.17.1-0-0")
    with ReleaseArchive(archive_path, release=release) as archive:
        assert archive.release is release
        assert archive.version == "v5.17.1-0-0"
        assert archive.path == archive_path
    with ReleaseArchive(archive_path) as archive:
        assert archive.release is None
        assert archive.version is None
