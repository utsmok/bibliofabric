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


def test_publication_accepts_live_nested_publisher_and_policy_shapes():
    pub = Publication.model_validate(
        {
            "id": 100,
            "system_metadata": {
                "id": 100,
                "publicly_visible": "yes",
                "date_created": "",
                "date_modified": "2026-12-20 12:00:00",
                "uri": "https://openpolicyfinder.jisc.ac.uk/id/publication/100",
            },
            "publishers": [
                {
                    "relationship_type": "commercial_publisher",
                    "publisher": {
                        "id": 284,
                        "name": [{"name": "Magnolia Press", "language": "en"}],
                        "imprint_of_id": [],
                        "imprints_id": [501, 502],
                    },
                }
            ],
            "publisher_policy": [
                {
                    "id": 3371,
                    "permitted_oa": [
                        {
                            "id": 90210,
                            "prerequisites": ["when_required_by_funder"],
                            "article_version": ["accepted"],
                            "location": ["institutional_repository"],
                            "embargo": {"amount": 1.5, "units": "years"},
                            "copyright_owner": ["authors", "publishers"],
                            "license": [
                                {
                                    "license": "cc_by",
                                    "version": 4.0,
                                }
                            ],
                        },
                        {
                            "id": 90211,
                            "prerequisites": None,
                            "location": None,
                            "embargo": {"amount": "", "units": "months"},
                        },
                    ],
                }
            ],
        }
    )
    assert pub.system_metadata is not None
    assert pub.system_metadata.date_created is None
    assert pub.system_metadata.date_modified is not None
    assert pub.publishers[0].publisher is not None
    assert pub.publishers[0].publisher.imprints_id == [501, 502]
    first_oa = pub.publisher_policy[0].permitted_oa[0]
    assert first_oa.prerequisites == ["when_required_by_funder"]
    assert first_oa.location == ["institutional_repository"]
    assert first_oa.embargo is not None
    assert first_oa.embargo.amount == 1.5
    assert first_oa.copyright_owner == ["authors", "publishers"]
    assert first_oa.license[0].version == 4.0
    second_oa = pub.publisher_policy[0].permitted_oa[1]
    assert second_oa.prerequisites is None
    assert second_oa.location is None
    assert second_oa.embargo is not None
    assert second_oa.embargo.amount is None
