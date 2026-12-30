"""Regression tests for live Open Policy Finder schema drift."""

from bibliofabric.openpolicyfinder.models import (
    Publication,
    Publisher,
    PublisherPolicy,
)
from bibliofabric.openpolicyfinder.models.common import IssnEntry


def test_publication_accepts_multilingual_publisher_name_list():
    pub = Publication.model_validate(
        {
            "id": 10,
            "publishers": [
                {
                    "relationship_type": "commercial_publisher",
                    "publisher": {
                        "id": 284,
                        "name": [{"name": "Magnolia Press", "language": "en"}],
                    },
                }
            ],
        }
    )
    assert pub.publishers[0].publisher is not None
    assert isinstance(pub.publishers[0].publisher.name, list)
    assert pub.publishers[0].publisher.name[0].name == "Magnolia Press"


def test_publisher_and_policy_accept_live_nested_shapes():
    publisher = Publisher.model_validate(
        {
            "id": 1,
            "policies": [{"id": 20, "permitted_oa": [{"id": 20}]}],
            "publications": [
                {
                    "id": 30,
                    "issns": [{"issn": "1941-6520", "type": "print"}],
                }
            ],
        }
    )
    assert isinstance(publisher.policies[0].permitted_oa, list)
    issn_entry = publisher.publications[0].issns[0]
    assert isinstance(issn_entry, IssnEntry)
    assert issn_entry.issn == "1941-6520"

    policy = PublisherPolicy.model_validate(
        {
            "id": 2,
            "publisher": {"id": 284, "name": [{"name": "Acme", "language": "en"}]},
            "publications": [
                {"id": 31, "issns": [{"issn": "2168-1007", "type": "electronic"}]}
            ],
        }
    )
    assert policy.publisher is not None
    assert isinstance(policy.publisher.name, list)


def test_publisher_summary_accepts_a_list_of_imprint_ids():
    """The live API sends ``imprints_id`` as a list (harvest of 2026-12)."""
    pub = Publication.model_validate(
        {"publishers": [{"publisher": {"id": 284, "imprints_id": [501, 502]}}]}
    )
    assert pub.publishers[0].publisher is not None
    assert pub.publishers[0].publisher.imprints_id == [501, 502]
