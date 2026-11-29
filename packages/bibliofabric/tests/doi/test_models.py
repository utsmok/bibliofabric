"""Wire shapes the models must accept: Handle values, JSON-LD forms, DataCite objects."""

from bibliofabric.doi import (
    AgencyAnswer,
    DataciteRecord,
    HandleRecord,
    HandleValueData,
    SchemaOrgThing,
)


def test_handle_value_accepts_the_site_shape():
    data = HandleValueData.model_validate(
        {
            "format": "site",
            "value": {
                "permission": "111111111111",
                "replication": [{"address": "https://a.example"}],
            },
        }
    )
    assert isinstance(data.value, dict)
    assert data.value["permission"] == "111111111111"


def test_handle_value_accepts_the_vlist_shape():
    data = HandleValueData.model_validate(
        {
            "format": "vlist",
            "value": [
                {"index": 1, "type": "URL", "data": "https://a.example/x"},
                {"index": 100, "type": "URL", "data": "https://b.example/x"},
            ],
        }
    )
    assert isinstance(data.value, list)
    assert data.value[1]["type"] == "URL"


def test_schemaorg_accepts_context_and_type_collections():
    thing = SchemaOrgThing.model_validate(
        {
            "@context": ["https://schema.org", {"@language": "en"}],
            "@type": ["SoftwareSourceCode", "Dataset"],
            "name": "A record",
        }
    )
    assert thing.context == ["https://schema.org", {"@language": "en"}]
    assert thing.type == ["SoftwareSourceCode", "Dataset"]


def test_schemaorg_still_accepts_the_string_forms():
    thing = SchemaOrgThing.model_validate(
        {
            "@context": "https://schema.org",
            "@type": "SoftwareSourceCode",
            "@id": "https://doi.org/10.1/x",
        }
    )
    assert thing.type == "SoftwareSourceCode"
    assert thing.id == "https://doi.org/10.1/x"


def test_datacite_accepts_any_values_in_publisher_and_titles():
    record = DataciteRecord.model_validate(
        {
            "id": "10.1/x",
            "publisher": {"name": "Example Press", "publisherIdentifier": 12345},
            "titles": [{"title": "A title", "attributes": {"lang": None}}],
        }
    )
    assert record.publisher == {"name": "Example Press", "publisherIdentifier": 12345}
    assert record.titles is not None
    assert record.titles[0]["title"] == "A title"


def test_agency_answer_accepts_the_wire_names_and_the_field_names():
    by_wire = AgencyAnswer.model_validate({"DOI": "10.1/x", "RA": "Crossref"})
    assert by_wire.doi == "10.1/x"
    assert by_wire.agency == "Crossref"
    by_field = AgencyAnswer(doi="10.1/x", agency="DataCite")
    assert by_field.model_dump(by_alias=True) == {
        "DOI": "10.1/x",
        "RA": "DataCite",
        "status": None,
    }


def test_handle_record_reads_response_code_through_the_alias():
    record = HandleRecord.model_validate({"responseCode": 1, "handle": "10.1/x"})
    assert record.response_code == 1
    assert record.model_dump(by_alias=True)["responseCode"] == 1
