"""Model behavior without I/O: aliases, coercion, and extra fields."""

import json
from pathlib import Path

from bibliofabric.raid.models import Raid, ServicePoint

FIXTURES = Path(__file__).parent / "fixtures"


def test_raid_parses_wire_names():
    fixture = json.loads((FIXTURES / "raid.json").read_text())
    raid = Raid.model_validate(fixture)
    assert raid.id == fixture["identifier"]["id"]
    identifier = raid.identifier
    assert identifier is not None
    assert identifier.registration_agency is not None
    assert (
        identifier.registration_agency.id
        == (fixture["identifier"]["registrationAgency"]["id"])
    )
    assert identifier.raid_agency_url == fixture["identifier"]["raidAgencyUrl"]
    owner = identifier.owner
    assert owner is not None
    assert owner.service_point == fixture["identifier"]["owner"]["servicePoint"]


def test_raid_keeps_undeclared_fields():
    raid = Raid.model_validate(
        {
            "identifier": {"id": "https://raid.org/10.26259/488751"},
            "brandNewField": {"anything": [1, 2]},
        }
    )
    extras = raid.model_extra
    assert extras is not None
    assert extras["brandNewField"] == {"anything": [1, 2]}


def test_raid_coerces_missing_containers_and_nulls():
    raid = Raid.model_validate(
        {
            "identifier": {
                "id": "https://raid.org/10.26259/488751",
                "owner": {"id": "https://ror.org/02stey378", "servicePoint": None},
            },
            "title": None,
            "contributor": None,
        }
    )
    assert raid.title == []
    assert raid.contributor == []
    identifier = raid.identifier
    assert identifier is not None
    assert identifier.owner is not None
    assert identifier.owner.service_point is None


def test_raid_id_property_is_none_without_identifier():
    raid = Raid.model_validate({"title": [{"text": "No identifier block"}]})
    assert raid.id is None


def test_service_point_reads_the_wire_names():
    point = ServicePoint.model_validate(
        {
            "id": 20000000,
            "name": "Raid AU",
            "identifierOwner": "https://ror.org/038sjwq14",
        }
    )
    assert point.id == 20000000
    assert point.name == "Raid AU"
    assert point.identifier_owner == "https://ror.org/038sjwq14"
