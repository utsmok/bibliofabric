"""The OpenapcRelease model, mapped from real Zenodo record payloads."""

import pytest

from bibliofabric.openapc import OpenapcRelease
from bibliofabric.zenodo.models import ZenodoRecord

from .conftest import (
    ARCHIVE_KEY,
    CONCEPT_ID,
    LATEST_VERSION,
    load_fixture,
    release_record,
)


def test_from_zenodo_maps_the_real_record():
    record = ZenodoRecord.model_validate(load_fixture("release_latest.json"))
    release = OpenapcRelease.from_zenodo(record)
    assert release.record_id == record.id
    assert release.concept_id == str(CONCEPT_ID)
    assert release.version == LATEST_VERSION
    assert release.date == "2026-12-09"
    assert release.title == "OpenAPC/openapc-de: TUHH APC + TA data 2025"
    assert release.file_key == ARCHIVE_KEY
    assert release.file_size == 119704514
    assert [file.key for file in release.files] == [ARCHIVE_KEY]


def test_a_record_with_several_files_has_no_single_archive():
    record = ZenodoRecord.model_validate(
        release_record(
            files=[
                {"key": "OpenAPC/openapc-de-v9.9.9.zip", "size": 10},
                {"key": "README.txt", "size": 2},
            ]
        )
    )
    release = OpenapcRelease.from_zenodo(record)
    assert release.file_key is None
    assert release.file_size is None
    assert [file.key for file in release.files] == [
        "OpenAPC/openapc-de-v9.9.9.zip",
        "README.txt",
    ]


def test_a_record_without_files_has_no_archive():
    record = ZenodoRecord.model_validate(release_record(files=[]))
    release = OpenapcRelease.from_zenodo(record)
    assert release.file_key is None
    assert release.files == []


def test_a_record_without_version_stays_valid():
    payload = release_record()
    del payload["metadata"]["version"]
    record = ZenodoRecord.model_validate(payload)
    release = OpenapcRelease.from_zenodo(record)
    assert release.version is None


def test_a_record_needs_an_id():
    with pytest.raises(ValueError, match="id"):
        OpenapcRelease.model_validate({"version": "v5.17.1-0-0"})
