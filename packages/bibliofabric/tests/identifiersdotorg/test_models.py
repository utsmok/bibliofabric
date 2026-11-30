"""Models against real trimmed payloads, without I/O."""

from bibliofabric.identifiersdotorg import (
    Institution,
    Location,
    Namespace,
    RegistryResource,
    ResolvedResource,
    ReverseMatch,
    iter_resolver_dataset,
)

from .conftest import FIXTURES, load_fixture

NAMESPACE_PAGE = load_fixture("namespace_page.json")
NAMESPACE_SINGLE = load_fixture("namespace_single.json")
RESOURCE_PAGE = load_fixture("resource_page.json")
INSTITUTION_SINGLE = load_fixture("institution_single.json")
LOCATION_SINGLE = load_fixture("location_single.json")
RESOLUTION = load_fixture("resolution_taxonomy.json")
REVERSE = load_fixture("resolution_reverse.json")


def test_namespace_fields_from_real_payload():
    record = Namespace.model_validate(NAMESPACE_PAGE["_embedded"]["namespaces"][0])
    assert record.prefix == "genedb"
    assert record.mir_id == "MIR:00000106"
    assert record.pattern == r"^[\w\d\.-]*$"
    assert record.deprecated is True
    assert record.created is not None
    assert record.created.year == 2019
    assert record.deprecation_date is not None
    assert record.namespace_embedded_in_lui is False


def test_dataset_namespace_carries_nested_resources():
    datasets = list(iter_resolver_dataset(FIXTURES / "dataset_trimmed.json"))
    assert len(datasets) == 3
    genedb = next(n for n in datasets if n.prefix == "genedb")
    assert genedb.id == 341
    assert genedb.resources[0].url_pattern == "https://www.genedb.org/gene/{$id}"
    institution = genedb.resources[0].institution
    assert institution is not None and institution.location is not None
    assert institution.location.country_code == "GB"


def test_resource_fields_from_real_payload():
    record = RegistryResource.model_validate(RESOURCE_PAGE["_embedded"]["resources"][0])
    assert record.mir_id == "MIR:00100009"
    assert record.provider_code == "ebi"
    assert record.official is True
    assert (
        record.url_pattern
        == "https://www.ebi.ac.uk/chebi/searchId.do?chebiId=CHEBI:{$id}"
    )
    assert record.protected_urls is False


def test_institution_and_location():
    institution = Institution.model_validate(INSTITUTION_SINGLE)
    assert institution.id == 2
    assert institution.name == "European Bioinformatics Institute"
    assert institution.ror_id == "https://ror.org/02catss52"
    location = Location.model_validate(LOCATION_SINGLE)
    assert location.country_name == "United Kingdom"
    assert location.country_code is None
    dataset_institution = (
        list(iter_resolver_dataset(FIXTURES / "dataset_trimmed.json"))[0]
        .resources[0]
        .institution
    )
    assert dataset_institution is not None
    assert dataset_institution.location is not None
    assert dataset_institution.location.country_code == "GB"


def test_resolved_resource_and_recommendation():
    payload = RESOLUTION["payload"]["resolvedResources"]
    first = ResolvedResource.model_validate(payload[0])
    assert first.namespace_prefix == "taxonomy"
    assert first.compact_identifier_resolved_url == (
        "https://www.ebi.ac.uk/ena/data/view/Taxon:9606"
    )
    assert first.institution is not None
    assert first.institution.location is not None
    assert first.institution.location.country_code == "GB"
    assert first.recommendation is not None
    assert first.recommendation.recommendation_index == 45


def test_reverse_match():
    match = ReverseMatch.model_validate(REVERSE["payload"])
    assert match.prefix == "intact"
    assert match.possible_idorg_curie == "intact:EBI-2307691"
    assert match.lui_pattern_match is True
    assert match.similarity_score == 100.0
