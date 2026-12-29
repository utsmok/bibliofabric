"""Model parsing against trimmed live payloads."""

from datetime import UTC, date, datetime, timedelta

import pytest

from bibliofabric.exceptions import (
    APIError,
    ConfigurationError,
    NotFoundError,
    WithheldError,
)
from bibliofabric.mendeleydata import (
    MendeleyDataCustomer,
    MendeleyDataDataset,
    MendeleyDataFile,
    MendeleyDataFolder,
    MendeleyDataMetrics,
    MendeleyDataSnapshot,
    MendeleyDataVersion,
)
from bibliofabric.mendeleydata.unwrapper import MendeleyDataUnwrapper, envelope_error

from ..conftest import DATASET_ID, FILE_ID, load_fixture

DATASET = load_fixture("dataset.json")
RICH = load_fixture("dataset_rich.json")
EMBARGO = load_fixture("dataset_embargo.json")
NO_OWNER = load_fixture("dataset_no_owner.json")
VERSION_1 = load_fixture("dataset_version_1.json")
VERSIONS = load_fixture("versions.json")
FILE = load_fixture("file.json")
FILES_VERSION = load_fixture("files_version.json")
FOLDERS = load_fixture("folders.json")
SNAPSHOT = load_fixture("snapshot.json")
SNAPSHOT_INSTITUTIONS = load_fixture("snapshot_institutions.json")
METRICS = load_fixture("metrics.json")
CUSTOMER = load_fixture("customer.json")


def test_dataset_detail_parses():
    got = MendeleyDataDataset.model_validate(DATASET)
    assert got.id == DATASET_ID
    assert got.name == DATASET["name"]
    assert got.version == 2
    assert got.doi is not None and got.doi.id == "10.17632/2ysyhzww6t.2"
    assert got.versioned_doi == "10.17632/2ysyhzww6t.2"
    assert got.dataset_doi == "10.17632/2ysyhzww6t"
    assert got.publish_date == datetime(2026, 11, 9, 15, 2, 18, 25000, tzinfo=UTC)
    assert got.created_on is not None and got.created_on.utcoffset() == timedelta(0)
    assert got.available is True and got.confidential is False
    assert got.data_licence is not None and got.data_licence.short_name == "MIT"
    assert got.owner is not None and got.owner.name == "John Ballantyne"
    assert [c.name for c in got.contributors][:2] == [
        "Gaurav Harsha",
        "Agnieszka Jażdżewska",
    ]
    assert got.contributors[0].institution is not None
    assert got.contributors[0].institution.ror_id == "https://ror.org/00jmfr291"
    assert got.articles[0].journal is not None
    assert got.articles[0].journal.issn == "0010-4655"
    assert got.categories[0].label == "Condensed Matter Physics"
    assert (
        got.links is not None
        and got.links.view == "https://data.mendeley.com/datasets/2ysyhzww6t"
    )
    assert got.repository is not None and got.repository.id == "MENDELEY_DATA"
    assert got.metrics is not None and got.metrics.views == 0
    assert got.size == 47145476


def test_dataset_files_parse():
    got = MendeleyDataDataset.model_validate(DATASET)
    assert len(got.files) == 1
    file = got.files[0]
    assert file.id == FILE_ID
    assert file.filename == "green_mbpt_v1.0.0.zip"
    assert file.folder_id is None
    assert file.sha256 == DATASET["files"][0]["content_details"]["sha256_hash"]
    assert file.download_url == DATASET["files"][0]["content_details"]["download_url"]
    details = file.content_details
    assert details is not None
    assert details.size == 47145476 and details.content_type == "application/zip"
    assert details.created_date == datetime(2026, 11, 9, 10, 24, 17, 747000, tzinfo=UTC)
    assert details.download_expiry_time == "2126-12-28T23:41:20.910613623Z"
    assert file.metrics is not None and file.metrics.downloads == 0
    assert file.status == "COMPLETED"
    assert file.last_modified_date is None


def test_versions_inside_the_record_and_from_the_versions_route():
    inside = MendeleyDataDataset.model_validate(DATASET).versions
    assert [v.version for v in inside] == [2, 1]
    assert isinstance(inside[0].publish_date, datetime)
    assert inside[0].available is True
    route = [MendeleyDataVersion.model_validate(entry) for entry in VERSIONS]
    assert [v.version for v in route] == [1, 2]
    assert route[0].publish_date == date(2024, 9, 24)
    assert route[0].embargo_date is None


def test_dataset_with_embargo_funder_and_related_links():
    got = MendeleyDataDataset.model_validate(EMBARGO)
    assert got.embargo_date == datetime(2026, 9, 30, 23, 59, 59, tzinfo=UTC)
    assert got.versions[1].embargo_date == datetime(2025, 7, 30, 23, 59, 59, tzinfo=UTC)
    rich = MendeleyDataDataset.model_validate(RICH)
    assert rich.related_links[0].href == "https://doi.org/10.1016/j.jinteco.2023.103755"
    assert (
        rich.institutions[0].name
        == "Singapore Management University School of Economics"
    )
    assert rich.files[0].folder_id == "b2d13086-9082-4227-85a7-7d0b81192d2b"


def test_dataset_without_owner_and_other_spellings():
    got = MendeleyDataDataset.model_validate(NO_OWNER)
    assert got.owner is None and got.owner_id is None
    assert got.channel == "EES"
    older = MendeleyDataDataset.model_validate(VERSION_1)
    assert older.version == 1
    assert older.doi is not None and older.doi.id == "10.17632/2ysyhzww6t.1"
    assert older.dataset_doi == "10.17632/2ysyhzww6t"
    # The record of an older version has no ``files`` key and ``size: 0``;
    # the files route lists its files folder by folder.
    assert "files" not in VERSION_1
    assert older.files == [] and older.size == 0


def test_file_from_the_files_route_parses():
    got = MendeleyDataFile.model_validate(FILE)
    assert got.id == FILE_ID and got.description == "Program files"
    assert got.last_modified_date is not None
    listed = [MendeleyDataFile.model_validate(entry) for entry in FILES_VERSION]
    assert listed[0].filename == "green-mbpt-CPC.zip"
    assert listed[0].content_details is not None
    assert listed[0].last_modified_date == datetime(
        2024, 9, 24, 8, 18, 2, 70000, tzinfo=UTC
    )
    assert listed[0].sha256 == FILES_VERSION[0]["content_details"]["sha256_hash"]


def test_folders_parse():
    got = [MendeleyDataFolder.model_validate(entry) for entry in FOLDERS]
    assert [f.name for f in got] == ["Leg 1 FR", "Leg 2 FL"]
    assert got[0].parent_id == FOLDERS[0]["parent_id"]
    assert got[0].created_date == datetime(2021, 6, 15, 7, 19, 39, 663000)
    naive = got[0].created_date
    assert naive is not None and naive.tzinfo is None


def test_snapshot_parses_both_shapes():
    got = MendeleyDataSnapshot.model_validate(SNAPSHOT)
    assert got.doi == "10.17632/gzzk9tgzj2.1"
    assert got.is_confidential is False and got.is_metadata_only is False
    assert got.owner is not None and got.owner.name == "Aleksandra Bączkiewicz"
    assert got.owner.profile is not None and got.owner.profile.id == got.owner.id
    assert got.customer is not None and got.customer.name == "Mendeley Guests"
    assert got.licence is not None and got.licence.short_name == "CC0 1.0"
    assert got.funders[0].name == "National Science Centre"
    assert got.funders[0].parent_name is None
    assert got.related_links[0].relation_type == "derived_from"
    first = got.contributors[0]
    assert first.orcid_id == "0000-0002-4415-9414"
    detail = first.institution_detail
    assert detail is not None and detail.url == "https://usz.edu.pl"
    assert detail.edm_identifier[0].value == "https://ror.org/05vmz5070"
    assert detail.location is not None and detail.location.country_code == "PL"
    other = MendeleyDataSnapshot.model_validate(SNAPSHOT_INSTITUTIONS)
    assert len(other.institutions) == 3
    assert other.funders == [] and other.related_links == []


def test_metrics_and_customer_parse():
    got = MendeleyDataMetrics.model_validate(METRICS)
    assert got.dataset_views == 276 and got.dataset_file_downloads == 68
    assert [(m.file_id, m.file_downloads) for m in got.file_metrics][:1] == [("zip", 9)]
    customer = MendeleyDataCustomer.model_validate(CUSTOMER)
    assert customer.name == "Mendeley Guests" and customer.is_guest is True
    assert customer.config is not None
    assert customer.config.doi_prefix == "10.17632"
    assert customer.config.dataset_size_limit == 10737418240
    assert customer.config.moderation_notification_address == ""


def test_extra_keys_are_absorbed_and_null_lists_empty():
    payload = dict(DATASET)
    payload["brandNewUpstreamField"] = {"a": 1}
    got = MendeleyDataDataset.model_validate(payload)
    assert got.model_dump()["brandNewUpstreamField"] == {"a": 1}
    snapshot = dict(SNAPSHOT, funders=None, institutions=None, contributors=None)
    parsed = MendeleyDataSnapshot.model_validate(snapshot)
    assert (
        parsed.funders == [] and parsed.institutions == [] and parsed.contributors == []
    )


def test_unwrapper_reads_bare_arrays_and_rejects_other_shapes():
    unwrapper = MendeleyDataUnwrapper()
    assert unwrapper.results(VERSIONS) == VERSIONS
    assert unwrapper.item(DATASET) is DATASET
    assert unwrapper.total(DATASET) is None
    assert unwrapper.next_cursor(VERSIONS) is None
    assert unwrapper.meta(DATASET) == {}
    with pytest.raises(APIError, match="instead of a JSON array"):
        unwrapper.results(DATASET)
    with pytest.raises(APIError, match="instead of a JSON object"):
        unwrapper.item(VERSIONS)
    with pytest.raises(APIError, match="instead of a JSON object"):
        unwrapper.item("not a record")


def test_envelope_error_maps_the_body_status():
    assert envelope_error(VERSIONS) is None
    assert envelope_error({"error": "not a status"}) is None
    assert envelope_error([1, 2]) is None
    missing = envelope_error({"error": 404})
    assert isinstance(missing, NotFoundError)
    assert missing.body == {"error": 404}
    assert "status 404" in str(missing)
    withheld = envelope_error({"error": 451})
    assert isinstance(withheld, WithheldError)
    dataset_missing = envelope_error(load_fixture("error_dataset_404.json"))
    assert isinstance(dataset_missing, NotFoundError)
    assert "error - dataset not found" in str(dataset_missing)
    rejected = envelope_error({"error": 400})
    assert isinstance(rejected, ConfigurationError)
    unexpected = envelope_error({"error": 503, "note": "down"})
    assert type(unexpected) is APIError
    assert unexpected.body == {"error": 503, "note": "down"}
