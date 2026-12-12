"""Client construction, settings, and the export record adapter."""

from bibliofabric.export import as_record
from bibliofabric.pubtator import (
    BiocExport,
    PubtatorClient,
    PubtatorSettings,
    SearchDocument,
)

from ..conftest import BASE_URL, load_fixture, search_hit


def test_client_builds_with_the_upstream_base_url(settings):
    client = PubtatorClient(settings=settings)
    assert client.base_url == BASE_URL


def test_settings_defaults():
    settings = PubtatorSettings(_env_file=None)
    assert settings.max_requests_per_second == 3.0
    assert settings.max_concurrency == 2


def test_resources_are_attached(settings):
    client = PubtatorClient(settings=settings)
    assert client.documents.path == "search/"
    assert client.export is not None
    assert client.entities is not None
    assert client.relations is not None


def test_search_document_to_export_record():
    document = SearchDocument.model_validate(search_hit())
    record = as_record(document)
    assert record.title is not None and record.title.startswith("In Alzheimer-prone")
    assert record.type == "article"
    assert record.pmid == "36092303"
    assert record.doi == "10.1093/braincomms/fcac216"
    assert record.year == 2022
    assert record.venue == "Brain Commun"
    assert [author.name for author in record.authors] == ["Ye F", "Funk Q"]
    assert record.source == "pubtator"
    assert record.source_id == "36092303"


def test_bioc_document_models_on_real_fixture():
    body = load_fixture("biocjson_document.json")
    export = BiocExport.model_validate(body)
    document = export.documents[0]
    assert document.composite_id == f"{document.pmid}|None"
    relations = document.relations
    infons = relations[0].infons
    assert infons is not None
    role1 = infons.role1
    assert role1 is not None
    assert role1.identifier == "MESH:D000077156"
    assert role1.normalized == ["D000077156"]
    role2 = infons.role2
    assert role2 is not None
    assert role2.normalized_id == "D008175"
    assert infons.score == "0.9988"
