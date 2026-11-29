"""Fixture parsing: trimmed real payloads validate against the models."""

import pytest
from pydantic import ValidationError as PydanticValidationError

from bibliofabric.zenodo import ZenodoCommunity, ZenodoFiles, ZenodoRecord

from ..conftest import load_fixture

RECORD = load_fixture("record.json")
SEARCH = load_fixture("search_page.json")
VERSIONS = load_fixture("versions_page.json")
FILES = load_fixture("files_list.json")
COMMUNITY = load_fixture("community.json")
COMMUNITIES = load_fixture("communities_page.json")
COMMUNITY_RECORDS = load_fixture("community_records_page.json")


def test_record_parses():
    record = ZenodoRecord.model_validate(RECORD)
    assert record.id == 24378467
    assert record.recid == "24378467"
    assert record.conceptrecid == "6347574"
    assert record.conceptdoi == "10.5281/zenodo.6347574"
    assert record.state == "done"
    assert record.status == "published"
    assert record.submitted is True
    assert record.revision == 4
    stats = record.stats
    assert stats is not None
    assert stats.downloads == 330100
    assert record.files[0].key == "v2.16-2026-11-19-ror-data.zip"
    assert record.files[0].checksum == "md5:0769f596ca9e8ebf87224a1ad93a7722"
    assert record.links["latest"].endswith("/versions/latest")


def test_record_metadata_parses():
    record = ZenodoRecord.model_validate(RECORD)
    metadata = record.metadata
    assert metadata is not None
    assert metadata.title == "ROR Data"
    assert metadata.publication_date == "2026-11-19"
    assert metadata.access_right == "open"
    assert metadata.version == "v2.16"
    assert metadata.resource_type is not None
    assert metadata.resource_type.type == "dataset"
    assert metadata.license is not None
    assert metadata.license.id == "cc-zero"
    assert metadata.creators[0].name == "Research Organization Registry"
    assert metadata.contributors[0].type == "ProjectManager"
    assert metadata.communities[0].id == "ror-data"
    assert metadata.keywords[0] == "ROR"


def test_concept_id_from_relations_and_conceptrecid():
    record = ZenodoRecord.model_validate(RECORD)
    assert record.concept_id == "6347574"
    assert record.metadata is not None
    assert record.metadata.concept_id == "6347574"
    bare = ZenodoRecord.model_validate({"id": 1})
    assert bare.concept_id is None
    assert bare.metadata is None or bare.metadata.concept_id is None


def test_search_hit_parses():
    record = ZenodoRecord.model_validate(SEARCH["hits"]["hits"][0])
    assert record.id == 24378467
    assert record.metadata is not None
    assert record.metadata.title == "ROR Data"


def test_version_page_hit_parses():
    record = ZenodoRecord.model_validate(VERSIONS["hits"]["hits"][0])
    assert record.id == 24378467
    assert record.conceptrecid == "6347574"
    older = ZenodoRecord.model_validate(VERSIONS["hits"]["hits"][1])
    assert older.metadata is not None
    assert older.metadata.version == "v2.15"


def test_files_listing_parses():
    files = ZenodoFiles.model_validate(FILES)
    assert files.enabled is True
    assert files.filenames == ["v2.16-2026-11-19-ror-data.zip"]
    entry = files.entries[0]
    assert entry.size == 40861154
    assert entry.mimetype == "application/zip"
    assert entry.status == "completed"
    assert entry.links["content"].endswith(
        "/files/v2.16-2026-11-19-ror-data.zip/content"
    )


def test_community_parses():
    parsed = ZenodoCommunity.model_validate(COMMUNITY)
    assert parsed.slug == "ror-data"
    assert parsed.id == "433f41f0-e824-4498-9ae9-87baadcc27c7"
    metadata = parsed.metadata
    assert metadata is not None
    assert metadata.title == "ROR Data"
    assert metadata.type is not None
    assert metadata.type.id == "project"
    assert metadata.organizations[0].name == "California Digital Library"
    assert parsed.deletion_status is not None
    assert parsed.deletion_status.is_deleted is False


def test_community_hit_parses():
    parsed = ZenodoCommunity.model_validate(COMMUNITIES["hits"]["hits"][0])
    assert parsed.created is not None
    assert parsed.links["records"].endswith("/records")


def test_community_records_hit_parses():
    record = ZenodoRecord.model_validate(COMMUNITY_RECORDS["hits"]["hits"][0])
    assert record.id == 24378467
    assert record.metadata is not None
    assert record.metadata.title == "ROR Data"


@pytest.mark.parametrize(
    "name",
    [
        "error_sort.json",
        "error_size.json",
        "error_page.json",
        "notfound.json",
        "deposit_forbidden.json",
    ],
)
def test_error_bodies_are_plain_json(name):
    body = load_fixture(name)
    assert isinstance(body.get("status"), int)
    assert isinstance(body.get("message"), str)


def test_record_requires_the_id():
    with pytest.raises(PydanticValidationError):
        ZenodoRecord.model_validate({})
