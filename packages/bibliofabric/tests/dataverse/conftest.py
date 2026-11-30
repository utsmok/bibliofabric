"""Shared fixtures and payload builders used by both test variants.

Settings are built with every relevant field explicit (and ``_env_file=None``)
so the suite never depends on the developer's shell or ``.env``. The variant
``client`` fixtures live in ``_async/conftest.py`` (and its generated
``_sync`` twin).
"""

import json
from pathlib import Path

import pytest

from bibliofabric.dataverse import DataverseSettings

BASE_URL = "https://dataverse.harvard.edu/api/v1/"
FIXTURES = Path(__file__).parent / "fixtures"

DATASET_ID = 46625
DATASET_PID = "doi:10.7910/DVN/27221"
FILE_ID = 2498426
FILE_PID = "doi:10.7910/DVN/27221/MFKS54"
ALIAS = "harvard"
SMALL_ALIAS = "SEE_Precursors"


def load_fixture(name: str) -> dict:
    """Load a trimmed real-API payload from ``tests/fixtures``."""
    return json.loads((FIXTURES / name).read_text())


@pytest.fixture
def settings():
    """Fast, deterministic settings: no throttle, no retries, no key."""
    return DataverseSettings(
        _env_file=None,
        api_key=None,
        base_url=BASE_URL,
        mailto=None,
        user_agent=None,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
    )


def field(type_name: str, value, *, multiple=False, type_class="primitive") -> dict:
    """One typed metadata field value like the API serves."""
    return {
        "typeName": type_name,
        "multiple": multiple,
        "typeClass": type_class,
        "value": value,
    }


def citation_block(title: str = "A dataset") -> dict:
    """A citation metadata block with the typed field shapes."""
    return {
        "displayName": "Citation Metadata",
        "name": "citation",
        "fields": [
            field("title", title),
            field(
                "author",
                [
                    {
                        "authorName": field("authorName", "Finch, Fiona"),
                        "authorAffiliation": field("authorAffiliation", "Lab"),
                    }
                ],
                multiple=True,
                type_class="compound",
            ),
            field(
                "subject", ["Other"], multiple=True, type_class="controlledVocabulary"
            ),
        ],
    }


def version(version_id: int = 42638, **fields) -> dict:
    """Minimal dataset version payload that validates against the model."""
    payload = {
        "id": version_id,
        "datasetId": DATASET_ID,
        "datasetPersistentId": DATASET_PID,
        "datasetType": "dataset",
        "storageIdentifier": "s3://10.7910/DVN/27221",
        "versionNumber": 1,
        "versionMinorNumber": 0,
        "versionState": "RELEASED",
        "lastUpdateTime": "2014-09-01T11:59:31Z",
        "releaseTime": "2014-09-01T00:00:00Z",
        "createTime": "2014-09-01T11:49:58Z",
        "license": {"name": "CC0 1.0"},
        "metadataBlocks": {"citation": citation_block()},
        "files": [],
    }
    payload.update(fields)
    return payload


def dataset(**fields) -> dict:
    """The ``/datasets/{id}`` answer for a minimal dataset."""
    payload = {
        "id": DATASET_ID,
        "identifier": "DVN/27221",
        "persistentUrl": f"https://doi.org/{DATASET_PID[4:]}",
        "protocol": "doi",
        "authority": "10.7910",
        "separator": "/",
        "publisher": "Harvard Dataverse",
        "publicationDate": "2014-09-01",
        "datasetType": "dataset",
        "storageIdentifier": "s3://10.7910/DVN/27221",
        "latestVersion": version(),
    }
    payload.update(fields)
    return envelope(payload)


def envelope(data, **extra) -> dict:
    """A Dataverse ``{"status": "OK", "data": ...}`` envelope."""
    body = {"status": "OK", "data": data}
    body.update(extra)
    return body


def search_item(type_name: str = "dataset", **fields) -> dict:
    """One search result item that validates against ``SearchResult``."""
    payload = {
        "name": "A dataset",
        "type": type_name,
        "url": f"https://doi.org/{DATASET_PID[4:]}",
        "global_id": DATASET_PID,
        "publicationStatuses": ["Published"],
    }
    if type_name == "dataset":
        payload.update(
            {
                "fileCount": 1,
                "versionId": 42638,
                "versionState": "RELEASED",
                "majorVersion": 1,
                "minorVersion": 0,
                "authors": ["Finch, Fiona"],
            }
        )
    elif type_name == "file":
        payload.update(
            {
                "file_id": FILE_ID,
                "file_persistent_id": FILE_PID,
                "file_type": "ZIP Archive",
                "file_content_type": "application/zip",
                "size_in_bytes": 2545568,
                "md5": "f57184de03766641c510cdc911d9fad1",
                "dataset_id": str(DATASET_ID),
                "dataset_name": "A dataset",
                "dataset_persistent_id": DATASET_PID,
                "dataset_citation": 'Finch, Fiona, 2014, "A dataset"',
            }
        )
    else:
        payload.update(
            {
                "identifier": SMALL_ALIAS,
                "description": "A dataverse",
                "affiliation": "Lab",
                "parentDataverseName": "Harvard Dataverse",
                "parentDataverseIdentifier": ALIAS,
            }
        )
    payload.update(fields)
    return payload


def search_envelope(items: list, **extra) -> dict:
    """A search envelope like the ones the API answers."""
    data = {
        "q": "*",
        "total_count": len(items),
        "start": 0,
        "spelling_alternatives": {},
        "items": items,
        "count_in_response": len(items),
    }
    data.update(extra)
    return envelope(data)


def file_entry(**fields) -> dict:
    """One file metadata entry that validates against ``FileMetadata``."""
    payload = load_fixture("file_by_id.json")["data"]
    payload.update(fields)
    return payload
