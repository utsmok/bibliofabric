"""Shared fixtures and payload builders used by both test variants.

Settings are built with every relevant field explicit (and ``_env_file=None``)
so the suite never depends on the developer's shell or ``.env``. The variant
``client`` fixtures live in ``tests/_async/conftest.py`` (and its generated
``tests/_sync`` twin).
"""

import json
import zipfile
from pathlib import Path

import pytest

from bibliofabric.openapc import OpenapcSettings

BASE_URL = "https://zenodo.org/api"
FIXTURES = Path(__file__).parent / "fixtures"

CONCEPT_ID = 6883472
RECORD_ID = 25017716
PINNED_ID = 24979400
LATEST_VERSION = "v5.17.2-1-0"
PINNED_VERSION = "v5.17.1-0-0"
ARCHIVE_KEY = f"OpenAPC/openapc-de-{LATEST_VERSION}.zip"


def load_fixture(name: str) -> dict:
    """Load a trimmed real-API payload from ``tests/fixtures``."""
    return json.loads((FIXTURES / name).read_text())


@pytest.fixture
def settings():
    """Fast, deterministic settings: no throttle, no retries, no credentials."""
    return OpenapcSettings(
        _env_file=None,
        api_token=None,
        mailto=None,
        user_agent=None,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
        concept_id=CONCEPT_ID,
    )


def release_record(
    record_id: int = RECORD_ID, version: str = LATEST_VERSION, **fields
) -> dict:
    """Minimal release record payload that validates against the model.

    The file list carries the release archive with the key every release
    so far uses (``OpenAPC/openapc-de-<version>.zip``). Pass ``files=``
    to override it.
    """
    files = fields.pop(
        "files",
        [
            {
                "id": "d8d876d4-4e47-4f09-91ea-a8cc9b3e0386",
                "key": f"OpenAPC/openapc-de-{version}.zip",
                "size": 119704514,
                "checksum": "md5:8c6f8e2ed7e377629313b76b2a88b458",
                "links": {
                    "self": (
                        f"https://zenodo.org/api/records/{record_id}/files/"
                        f"OpenAPC%2Fopenapc-de-{version}.zip/content"
                    )
                },
            }
        ],
    )
    payload = {
        "created": "2026-12-08T15:28:15.465699+00:00",
        "modified": "2026-12-08T15:28:15.659769+00:00",
        "id": record_id,
        "recid": str(record_id),
        "conceptrecid": str(CONCEPT_ID),
        "conceptdoi": f"10.5281/zenodo.{CONCEPT_ID}",
        "doi": f"10.5281/zenodo.{record_id}",
        "doi_url": f"https://doi.org/10.5281/zenodo.{record_id}",
        "title": f"OpenAPC/openapc-de: {version}",
        "metadata": {
            "title": f"OpenAPC/openapc-de: {version}",
            "doi": f"10.5281/zenodo.{record_id}",
            "publication_date": "2026-12-08",
            "description": "<p>Trimmed description.</p>",
            "access_right": "open",
            "creators": [{"name": "Christoph Broschinski", "affiliation": None}],
            "resource_type": {"title": "Dataset", "type": "dataset"},
            "version": version,
        },
        "files": files,
        "links": {
            "self": f"https://zenodo.org/api/records/{record_id}",
            "versions": f"https://zenodo.org/api/records/{record_id}/versions",
        },
    }
    payload.update(fields)
    return payload


def versions_envelope(records: list, *, total: int | None = None) -> dict:
    """A versions-route envelope like the one the API answers."""
    hits: dict = {"hits": records}
    if total is not None:
        hits["total"] = total
    return {"hits": hits, "links": {}}


def write_release_zip(dest: Path, *, root: str = "OpenAPC-openapc-de-test") -> Path:
    """Write a small release zip with the real layout and known rows.

    The ``data`` directory holds all five CSV files with two rows each,
    including one short row, plus a file outside ``data`` so member
    resolution has to anchor on the ``data`` directory.
    """
    bodies = {
        "apc_de.csv": (
            "institution,period,euro,doi,is_hybrid,publisher,journal_full_title,"
            "issn,issn_print,issn_electronic,issn_l,license_ref,"
            "indexed_in_crossref,pmid,pmcid,ut,url,doaj\n"
            "Universität Bielefeld,2023,250.0,10.1234/abc,TRUE,IEEE,IEEE Access,"
            "2169-3536,,,2169-3536,NA,TRUE,NA,NA,NA,NA,NA\n"
            "Universität Bielefeld,2023,1800,10.5678/def,FALSE,Elsevier,Food Policy,"
            "0306-9192,0306-9192,,0306-9192,NA,FALSE,NA,NA,NA,NA,NA\n"
        ),
        "transformative_agreements/transformative_agreements.csv": (
            "institution,period,euro,doi,is_hybrid,opt_out,publisher,"
            "journal_full_title,issn,issn_print,issn_electronic,issn_l,license_ref,"
            "indexed_in_crossref,pmid,pmcid,ut,url,doaj,agreement,group_id\n"
            "Universität Bielefeld,2023,250.0,10.1234/abc,TRUE,FALSE,IEEE,"
            "IEEE Access,2169-3536,,,2169-3536,NA,TRUE,NA,NA,NA,NA,NA,"
            "DEAL IEEE,IEEE2023\n"
        ),
        "transformative_agreements/contracts.csv": (
            "institution,consortium,contract_name,identifier,period_from,"
            "period_to,cost_type,euro,group_id\n"
            "Universität Bielefeld,Alliance,DEAL IEEE,IEEE2023,2023,2023,"
            "publishing fee,NA,IEEE2023\n"
        ),
        "additional_costs.csv": (
            "doi,colour charge,cover charge,page charge,permission,reprint,"
            "submission fee,payment fee,other\n"
            "10.1234/abc,NA,NA,500,NA,NA,NA,NA,NA\n"
        ),
        "bpc.csv": (
            "institution,period,euro,doi,backlist_oa,publisher,book_title,isbn,"
            "isbn_print,isbn_electronic,license_ref,indexed_in_crossref,doab\n"
            "Knowledge Unlatched,2019,1875,10.24415/9789087281953,TRUE,"
            "Leiden University Press,A Brief History of Islam in Europe,"
            "978-90-8728-195-3,NA,NA,NA,TRUE,TRUE\n"
            "Knowledge Unlatched,2020,1500,10.9999/short,TRUE,NA,NA\n"
        ),
    }
    with zipfile.ZipFile(dest, "w") as archive:
        archive.writestr(f"{root}/README.md", "# openapc-de\n")
        for name, body in bodies.items():
            archive.writestr(f"{root}/data/{name}", body)
    return dest
