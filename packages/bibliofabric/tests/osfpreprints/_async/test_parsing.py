"""Model validation against trimmed real-API payloads."""

import pytest

from bibliofabric.osfpreprints import (
    OsfCitation,
    OsfCitationStyle,
    OsfContributor,
    OsfFile,
    OsfIdentifier,
    OsfInstitution,
    OsfLicense,
    OsfPreprint,
    OsfPreprintProvider,
    OsfReviewAction,
    OsfStyledCitation,
    OsfSubject,
    OsfTaxonomy,
)

from ..conftest import load_fixture


def test_preprint_flattens_the_envelope():
    record = OsfPreprint.model_validate(load_fixture("preprint"))
    assert record.id == "muryv_v2"
    assert record.type == "preprints"
    assert record.title == "Free recall is sculpted by naturalistic event structure"
    assert record.is_published is True
    assert record.version == 2
    assert record.doi is None or isinstance(record.doi, str)
    assert record.has_data_links == "available"
    assert record.date_created is not None and record.date_created.year >= 2026
    assert record.provider_id == "psyarxiv"
    assert record.primary_file_id == "6b0d9b99be34d3760eeb8e0c"
    assert record.html_url and "osf.io" in record.html_url
    assert record.license_record is not None
    assert record.license_record.year == "2026"
    assert record.tags and record.subjects
    assert record.subjects[0][0].text == "Social and Behavioral Sciences"


def test_provider_reads_the_full_alias_attribute_set():
    record = OsfPreprintProvider.model_validate(load_fixture("provider"))
    assert record.id == "osf"
    assert record.name == "Open Science Framework"
    assert record.preprint_word == "preprint"
    assert record.footer_links == ""


def test_provider_read_of_the_spec_path_serves_fewer_attributes():
    record = OsfPreprintProvider.model_validate(load_fixture("provider_spec_path"))
    assert record.name == "Open Science Framework"
    assert record.banner_path is None
    assert record.subjects_acceptable == []


def test_file_records_validate_in_both_shapes():
    folder = OsfFile.model_validate(load_fixture("file_folder"))
    assert folder.kind == "folder"
    assert folder.preprint == "muryv_v2"
    assert folder.size is None

    file = OsfFile.model_validate(load_fixture("file"))
    assert file.kind == "file"
    assert file.size == 1905006
    assert file.materialized_path == "/preprint.pdf"
    assert file.extra is not None and file.extra["hashes"]["md5"]


def test_citation_keeps_the_attribute_type():
    citation = OsfCitation.model_validate(load_fixture("citation"))
    assert citation.id == "muryv_v2"
    assert citation.citation_type == "webpage"
    assert citation.author[0].family == "Zhang"


def test_styled_citation_carries_the_rendered_string():
    styled = OsfStyledCitation.model_validate(load_fixture("styled_citation"))
    assert styled.citation and "doi.org" in styled.citation


def test_contributor_reads_the_user_link():
    contributor = OsfContributor.model_validate(load_fixture("contributor"))
    assert contributor.index == 0
    assert contributor.permission == "admin"
    assert contributor.user_id == "t8qre"


def test_subject_reads_the_parent_link():
    subject = OsfSubject.model_validate(load_fixture("subject"))
    assert subject.text == "Cognitive Psychology"
    assert subject.parent_id is not None


def test_taxonomy_reads_parent_objects():
    taxonomy = OsfTaxonomy.model_validate(load_fixture("taxonomy"))
    assert taxonomy.child_count == 0
    assert taxonomy.parent and taxonomy.parent.text
    assert taxonomy.parents[0].id


def test_license_and_citation_style():
    license = OsfLicense.model_validate(load_fixture("license"))
    assert license.name and license.url

    # psyarxiv serves required_fields as plain field-name strings.
    strings = OsfLicense.model_validate(
        {
            "id": "x",
            "type": "licenses",
            "attributes": {"required_fields": ["year", "copyrightHolders"]},
        }
    )
    assert strings.required_fields == ["year", "copyrightHolders"]
    dicts = OsfLicense.model_validate(
        {
            "id": "y",
            "type": "licenses",
            "attributes": {"required_fields": [{"field": "year"}]},
        }
    )
    assert dicts.required_fields == [{"field": "year"}]

    style = OsfCitationStyle.model_validate(load_fixture("citation_style"))
    assert style.short_title == "APA"
    assert style.date_parsed is not None and style.date_parsed.year >= 2018


def test_spec_shaped_records_validate():
    identifier = OsfIdentifier.model_validate(load_fixture("identifier"))
    assert identifier.category == "doi"
    assert identifier.value == "10.31234/osf.io/k3dm9"

    institution = OsfInstitution.model_validate(load_fixture("institution"))
    assert institution.name == "Center for Open Science"

    action = OsfReviewAction.model_validate(load_fixture("review_action"))
    assert action.id == "w6atn"


def test_quirk_types_validate():
    """Upstream serves datetimes in a date field and ints in string fields."""
    record = OsfPreprint.model_validate(
        {
            "id": "x1_v1",
            "type": "preprints",
            "attributes": {"original_publication_date": "2025-09-15T04:00:00"},
        }
    )
    assert str(record.original_publication_date) == "2025-09-15 04:00:00"

    provider = OsfPreprintProvider.model_validate(
        {
            "id": "x",
            "type": "preprint-providers",
            "attributes": {"facebook_app_id": 1435929069870282},
        }
    )
    assert provider.facebook_app_id == 1435929069870282


@pytest.mark.parametrize(
    ("fixture", "model"),
    [
        ("preprint", OsfPreprint),
        ("provider", OsfPreprintProvider),
        ("file", OsfFile),
        ("citation", OsfCitation),
        ("contributor", OsfContributor),
        ("subject", OsfSubject),
        ("taxonomy", OsfTaxonomy),
    ],
)
def test_undocumented_keys_stay_available_as_extras(fixture, model):
    payload = dict(load_fixture(fixture))
    raw = payload.get("attributes")
    if isinstance(raw, dict):
        payload["attributes"] = {**raw, "future_attribute": {"nested": True}}
    else:
        payload["future_attribute"] = {"nested": True}
    record = model.model_validate(payload)
    assert record.model_extra
    assert record.model_extra["future_attribute"] == {"nested": True}
