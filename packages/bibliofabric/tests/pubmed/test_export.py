"""The PubMed article adapter against a real efetch record."""

import httpx

from bibliofabric.export.record import as_record
from bibliofabric.pubmed import PubmedArticle, Summary
from bibliofabric.pubmed.articlexml import parse_article_set

from .conftest import load_fixture, load_fixture_text


def test_pubmed_article_maps_the_export_record():
    body = parse_article_set(httpx.Response(200, text=load_fixture_text("efetch.xml")))
    work = PubmedArticle.model_validate(body[0])
    record = as_record(work)
    assert record.title and record.title.startswith("Motor neuron migration")
    assert record.type == "article"
    assert record.year == 2019
    assert record.doi == "10.1016/j.semcdb.2017.11.016"
    assert record.venue == "Seminars in cell & developmental biology"
    assert record.authors[0].family == "Kim"
    assert record.pmid == "29141180"
    assert record.source == "pubmed"


def test_summary_maps_the_export_record():
    payload = load_fixture("esummary.json")
    result = payload["result"]
    work = Summary.model_validate(result[result["uids"][0]])
    record = as_record(work)
    assert record.title and record.title.startswith("CRISPR functional screening")
    assert record.type == "article"
    assert record.year == 2026
    assert record.venue == "Int Immunopharmacol"
    assert record.volume == "191"
    assert record.source == "pubmed"
    assert record.source_id == "43111037"
