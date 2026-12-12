"""The Europe PMC article and citation adapters against real payloads."""

from bibliofabric.europepmc import Article, Citation
from bibliofabric.export.record import as_record

from .conftest import load_fixture


def test_article_maps_the_export_record():
    work = Article.model_validate(load_fixture("search_core_single.json"))
    record = as_record(work)
    assert record.title and record.title.startswith("Nanometre-scale thermometry")
    assert record.type == "article"
    assert record.year == 2013
    assert record.doi == "10.1038/nature12373"
    assert record.pmid == "23903748"
    assert len(record.authors) == 8
    assert record.source == "europepmc"
    assert record.source_id == "23903748"


def test_citation_maps_the_export_record():
    payload = load_fixture("citations.json")
    citations = payload["citationList"]["citation"]
    work = Citation.model_validate(citations[0])
    record = as_record(work)
    assert record.title
    assert record.year
    assert record.source == "europepmc"
    assert record.source_id
