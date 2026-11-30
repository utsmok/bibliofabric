"""Shared fixtures and payload builders used by both test variants."""

import json
from pathlib import Path

import pytest

from bibliofabric.ukrigtr import UkriGtrSettings

BASE_URL = "https://gtr.ukri.org/gtr/api/"

PROJECT_ID = "13D8539D-2FF6-4FAC-A36C-005678E6DAFF"
PERSON_ID = "001743F2-D7F0-4DC0-912A-ACB441351939"
ORG_ID = "9652E649-8274-44AC-96EC-EA0531CFBA52"
FUND_ID = "0000149F-C7A0-46CC-8824-20FD08E5171B"
PUBLICATION_ID = "1DC1ACF9-23B9-4187-900F-CD480F304A46"


def load_fixture(name: str) -> dict:
    """Load a trimmed real-API payload from ``tests/fixtures``."""
    path = Path(__file__).parent / "fixtures" / name
    return json.loads(path.read_text())


@pytest.fixture
def settings():
    """Fast, deterministic settings: no throttle, no retries.

    Every optional field is explicit (and ``_env_file=None``) so exported
    ``UKRIGTR_`` variables cannot change the behaviour under test.
    """
    return UkriGtrSettings(
        _env_file=None,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
        connect_timeout=None,
        follow_redirects=False,
        rate_limits={},
        user_agent=None,
        mailto=None,
    )


def envelope(item_key: str, records: list, **fields) -> dict:
    """Build a bulk response envelope like the API answers."""
    size = fields.pop("size", len(records))
    body = {
        "links": None,
        "ext": None,
        "page": fields.pop("page", 1),
        "size": size,
        "totalPages": fields.pop("totalPages", 1),
        "totalSize": fields.pop("totalSize", len(records)),
    }
    body.update(fields)
    body[item_key] = records
    return body


def link(href: str, rel: str) -> dict:
    """Build one record link."""
    return {"href": href, "rel": rel, "start": None, "end": None, "otherAttributes": {}}


def project_record(record_id: str = PROJECT_ID, **fields) -> dict:
    """Minimal project record that validates against the model."""
    record = {
        "links": {
            "link": [
                link(f"http://gtr.ukri.org/gtr/api/persons/{PERSON_ID}", "PI_PER"),
                link(f"http://gtr.ukri.org/gtr/api/organisations/{ORG_ID}", "LEAD_ORG"),
            ]
        },
        "ext": None,
        "id": record_id,
        "outcomeid": None,
        "href": f"http://gtr.ukri.org/gtr/api/projects/{record_id}",
        "created": 1788431759000,
        "updated": None,
        "identifiers": {"identifier": [{"value": "TS/I000658/1", "type": "RCUK"}]},
        "title": "Building Banter",
        "status": "Closed",
        "grantCategory": "Research Grant",
        "leadFunder": "EPSRC",
        "leadOrganisationDepartment": "Bartlett School",
        "abstractText": "An abstract.",
        "techAbstractText": None,
        "potentialImpact": None,
        "start": None,
        "end": None,
        "healthCategories": {"healthCategory": []},
        "researchSubjects": {
            "researchSubject": [
                {
                    "id": "B8818167-2E8B-4949-A5A9-5E6B1AAB0825",
                    "text": "Energy",
                    "percentage": 33,
                },
            ]
        },
        "researchTopics": {"researchTopic": []},
        "researchActivities": {"researchActivity": []},
        "rcukProgrammes": {"rcukProgramme": []},
        "participantValues": None,
    }
    record.update(fields)
    return record


def person_record(record_id: str = PERSON_ID, **fields) -> dict:
    """Minimal person record that validates against the model."""
    record = {
        "links": {
            "link": [
                link(f"http://gtr.ukri.org/gtr/api/projects/{PROJECT_ID}", "COI_PER"),
                link(f"http://gtr.ukri.org/gtr/api/organisations/{ORG_ID}", "EMPLOYED"),
            ]
        },
        "ext": None,
        "id": record_id,
        "outcomeid": None,
        "href": f"http://gtr.ukri.org/gtr/api/persons/{record_id}",
        "created": 1788431758000,
        "updated": None,
        "firstName": "Laura",
        "otherNames": "",
        "surname": "Conforti",
        "email": None,
        "orcidId": None,
    }
    record.update(fields)
    return record


def organisation_record(record_id: str = ORG_ID, **fields) -> dict:
    """Minimal organisation record that validates against the model."""
    record = {
        "links": {"link": []},
        "ext": None,
        "id": record_id,
        "outcomeid": None,
        "href": f"http://gtr.ukri.org/gtr/api/organisations/{record_id}",
        "created": 1704383266000,
        "updated": None,
        "name": "GCRF",
        "regNumber": None,
        "website": None,
        "addresses": {"address": []},
    }
    record.update(fields)
    return record


def fund_record(record_id: str = FUND_ID, **fields) -> dict:
    """Minimal fund record that validates against the model."""
    record = {
        "links": {
            "link": [
                link(f"http://gtr.ukri.org/gtr/api/organisations/{ORG_ID}", "FUNDER"),
                link(f"http://gtr.ukri.org/gtr/api/projects/{PROJECT_ID}", "FUNDED"),
            ]
        },
        "ext": None,
        "id": record_id,
        "outcomeid": None,
        "href": f"http://gtr.ukri.org/gtr/api/funds/{record_id}",
        "created": 1788431797000,
        "updated": None,
        "start": 1707868800000,
        "end": 1762992000000,
        "valuePounds": {"currencyCode": "GBP", "amount": 250704},
        "category": "INCOME_ACTUAL",
        "type": "Research Grant",
    }
    record.update(fields)
    return record


def publication_record(record_id: str = PUBLICATION_ID, **fields) -> dict:
    """Minimal publication outcome that validates against the model."""
    record = {
        "links": {
            "link": [
                link(f"http://gtr.ukri.org/gtr/api/projects/{PROJECT_ID}", "PROJECT"),
            ]
        },
        "ext": None,
        "id": record_id,
        "outcomeid": "61fe2c2566c04",
        "href": f"http://gtr.ukri.org/gtr/api//outcomes/publications/{record_id}",
        "created": 1788431883000,
        "updated": None,
        "title": "Germinal center derived B cell memory without T cells.",
        "type": "Journal Article/Review",
        "abstractText": None,
        "journalTitle": "The Journal of experimental medicine",
        "datePublished": 1640995200000,
        "pubMedId": "35171242",
        "doi": "http://dx.doi.org/10.1084/jem.20220012",
        "author": "Zhang Y",
    }
    record.update(fields)
    return record


def key_finding_record(
    record_id: str = "51F44E66-BBA6-42A3-A18C-F3A861312393", **fields
) -> dict:
    """Minimal key finding outcome that validates against the model."""
    record = {
        "links": {
            "link": [
                link(f"http://gtr.ukri.org/gtr/api/projects/{PROJECT_ID}", "PROJECT"),
            ]
        },
        "ext": None,
        "id": record_id,
        "outcomeid": "r_190488620377598d2a",
        "href": f"http://gtr.ukri.org/gtr/api//outcomes/keyfindings/{record_id}",
        "created": 1788431839000,
        "updated": None,
        "description": "A key finding.",
        "supportingUrl": None,
    }
    record.update(fields)
    return record


def outcome_page(p1_publications: list, p2_types: dict | None = None) -> dict:
    """Build a merged outcomes envelope with one list per type."""
    body = {
        "ext": None,
        "page": 1,
        "size": len(p1_publications),
        "totalPages": 24861,
        "totalSize": 2486036,
        "publication": p1_publications,
    }
    body.update(p2_types or {})
    return body
