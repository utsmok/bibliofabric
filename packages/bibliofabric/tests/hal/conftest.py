"""Shared fixtures and payload builders used by both test variants."""

import json
from pathlib import Path

import pytest

from bibliofabric.hal import HalSettings

BASE_URL = "https://api.archives-ouvertes.fr"
FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> dict:
    """Load a trimmed real-API payload from ``tests/fixtures``."""
    return json.loads((FIXTURES / name).read_text())


@pytest.fixture
def settings():
    """Fast, deterministic settings: no throttle, no retries."""
    return HalSettings(
        _env_file=None,
        timeout=5.0,
        max_retries=0,
        max_requests_per_second=None,
        max_concurrency=4,
        user_agent=None,
        mailto=None,
    )


def search_envelope(
    records: list[dict],
    *,
    num_found: int | None = None,
    next_cursor_mark: str | None = None,
    **meta: object,
) -> dict:
    """Build a Solr ``/search/`` response envelope."""
    body: dict = {
        "response": {
            "numFound": num_found if num_found is not None else len(records),
            "start": 0,
            "maxScore": 1.0,
            "docs": records,
        }
    }
    if next_cursor_mark is not None:
        body["nextCursorMark"] = next_cursor_mark
    body.update(meta)
    return body


def document_record(record_id: str = "3923934", **fields) -> dict:
    """Minimal HAL document record that validates against the model."""
    record = {
        "docid": record_id,
        "halId_s": f"hal-{record_id.rjust(8, '0')}",
        "uri_s": f"https://hal.science/hal-{record_id.rjust(8, '0')}v1",
        "label_s": "One label.",
        "title_s": ["One title"],
        "authFullName_s": ["One Author"],
        "docType_s": "ART",
        "doiId_s": "10.1234/example",
        "fileMain_s": f"https://hal.science/hal-{record_id.rjust(8, '0')}/document",
    }
    record.update(fields)
    return record


def structure_record(record_id: str = "121353", **fields) -> dict:
    """Minimal structure record that validates against the model."""
    record = {
        "docid": record_id,
        "label_s": "Division of Medicine",
        "name_s": "Division of Medicine",
        "type_s": "laboratory",
        "country_s": "gb",
        "valid_s": "INCOMING",
        "parentDocid_i": [300875],
        "parentName_s": ["University College London [UCL]"],
    }
    record.update(fields)
    return record


def journal_record(record_id: str = "18452", **fields) -> dict:
    """Minimal journal record that validates against the model."""
    record = {
        "docid": record_id,
        "title_s": "Quantum Electronics",
        "issn_s": "1063-7818",
        "eissn_s": "1468-4799",
        "publisher_s": "Turpion",
        "valid_s": "VALID",
    }
    record.update(fields)
    return record


def author_record(record_id: str = "164005-0", **fields) -> dict:
    """Minimal author record that validates against the model."""
    record = {
        "docid": record_id,
        "form_i": 164005,
        "firstName_s": "Carole",
        "lastName_s": "Graff",
        "fullName_s": "Carole Graff",
        "valid_s": "INCOMING",
    }
    record.update(fields)
    return record


def domain_record(record_id: str = "1", **fields) -> dict:
    """Minimal domain record that validates against the model."""
    record = {
        "docid": record_id,
        "code_s": "chim",
        "label_s": "chim = Chimie",
        "en_domain_s": "Chemical Sciences",
        "fr_domain_s": "Chimie",
        "level_i": 0,
        "haveNext_bool": True,
    }
    record.update(fields)
    return record


def instance_record(record_id: str = "9", **fields) -> dict:
    """Minimal portal instance record that validates against the model."""
    record = {
        "id": record_id,
        "code": "tel",
        "name": "TEL - Thèses en ligne",
        "url": "https://theses.hal.science",
        "deprecated": "false",
    }
    record.update(fields)
    return record


def project_record(record_id: str = "1389", **fields) -> dict:
    """Minimal project record that validates against the model."""
    record = {
        "docid": record_id,
        "title_s": "An example project title.",
        "acronym_s": "PARURES",
        "reference_s": "ANR-06-BLAN-0273",
        "valid_s": "VALID",
    }
    record.update(fields)
    return record


def metadata_record(record_id: str = "564", **fields) -> dict:
    """Minimal metadata record that validates against the model."""
    record = {
        "docid": record_id,
        "metaName_s": "dumas_degreeSubject",
        "metaValue_s": "37",
        "label_s": "dumas_degreeSubject : Arts, lettres, langues, communication",
        "metaLabel_s": ["Arts, lettres, langues, communication"],
        "fr_metaLabel_s": "Arts, lettres, langues, communication",
    }
    record.update(fields)
    return record


def doctype_envelope() -> dict:
    """The non-Solr envelope ``/ref/doctype`` answers."""
    return {
        "response": {
            "lst": {"int": ["0", "0"]},
            "result": {
                "doc": [
                    {
                        "str": ["ART", "Article dans une revue"],
                        "arr": {"doc": [{"str": ["ARTREV", "article de synthèse"]}]},
                    },
                    {"str": ["COMM", "Communication dans un congrès"]},
                ]
            },
        }
    }


def error_envelope() -> dict:
    """The 200 error envelope HAL answers for a rejected query."""
    return {"error": {"msg": "Error. See help : /docs"}}
