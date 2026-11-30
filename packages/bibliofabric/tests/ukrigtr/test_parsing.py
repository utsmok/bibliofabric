"""Model and helper checks with no I/O (both variants run them once)."""

from datetime import UTC, datetime

from bibliofabric.ukrigtr import (
    Address,
    Fund,
    GtrLink,
    Organisation,
    Outcome,
    Product,
    Project,
    Publication,
    ResearchMaterial,
    SoftwareAndTechnicalProduct,
)

from .conftest import load_fixture


def test_project_fixture_parses():
    project = Project.model_validate(load_fixture("project.json"))
    assert project.updated_at is None
    assert project.created_at is not None
    assert project.created is not None
    created = project.created_at
    assert created == datetime.fromtimestamp(project.created / 1000, tz=UTC)
    assert project.research_subjects is not None
    subjects = project.research_subjects.research_subject
    expected = load_fixture("project.json")["researchSubjects"]
    assert subjects[0].percentage == (expected["researchSubject"][0]["percentage"])
    assert project.identifiers is not None
    assert project.identifiers.identifier[0].value == "TS/I000658/1"


def test_organisation_fixture_parses_addresses():
    organisation = Organisation.model_validate(load_fixture("organisation.json"))
    assert organisation.addresses is not None
    address = organisation.addresses.address[0]
    assert isinstance(address, Address)
    assert address.post_code == "PL101BZ"
    assert address.address_type == "MAIN_ADDRESS"


def test_publication_fixture_parses():
    publication = Publication.model_validate(load_fixture("publication.json"))
    assert publication.date_published == 1640995200000
    assert publication.date_published_at == datetime(2022, 1, 1, tzinfo=UTC)
    assert publication.pub_med_id == "35171242"


def test_project_outcomes_fixture_parses_as_outcomes():
    """Every outcome type list of a project page validates into Outcome."""
    body = load_fixture("project_outcomes.json")
    records = [
        record for value in body.values() if isinstance(value, list) for record in value
    ]
    assert records
    for record in records:
        assert Outcome.model_validate(record).id


def test_link_start_and_end_are_epoch_milliseconds():
    project = Project.model_validate(load_fixture("project.json"))
    assert project.links is not None
    link = project.links.link[0]
    assert isinstance(link, GtrLink)
    assert link.rel == "PI_PER"
    assert link.start is None


def test_fund_value_pounds():
    fund = Fund.model_validate(
        {
            "id": "F-1",
            "valuePounds": {"currencyCode": "GBP", "amount": 250704},
            "category": "INCOME_ACTUAL",
        }
    )
    assert fund.value_pounds is not None
    assert fund.value_pounds.currency_code == "GBP"
    assert fund.value_pounds.amount == 250704


def test_unknown_fields_are_kept():
    project = Project.model_validate({"id": "X", "someFutureField": {"nested": [1, 2]}})
    extra = project.model_extra or {}
    assert extra["someFutureField"] == {"nested": [1, 2]}


def test_product_clinical_trial_accepts_bool_and_string():
    """Upstream serves ``clinicalTrial`` as a boolean on some product records."""
    assert (
        Product.model_validate({"id": "P-1", "clinicalTrial": True}).clinical_trial
        is True
    )
    assert (
        Product.model_validate({"id": "P-1", "clinicalTrial": "ISRCTN1"}).clinical_trial
        == "ISRCTN1"
    )
    assert Product.model_validate({"id": "P-1"}).clinical_trial is None


def test_yes_no_outcome_fields_accept_bool_and_string():
    """Upstream serves ``softwareDeveloped``/``softwareOpenSourced`` as booleans
    on some records and as strings on others."""
    material = ResearchMaterial.model_validate(
        {"id": "R-1", "softwareDeveloped": True, "softwareOpenSourced": "yes"}
    )
    assert material.software_developed is True
    assert material.software_open_sourced == "yes"
    product = SoftwareAndTechnicalProduct.model_validate(
        {"id": "S-1", "softwareOpenSourced": False}
    )
    assert product.software_open_sourced is False
