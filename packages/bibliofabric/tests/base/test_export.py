"""The BASE document adapter against a real Solr search response."""

from xml.etree import ElementTree

from bibliofabric.base import Document
from bibliofabric.base.solr import parse_search_response
from bibliofabric.base.unwrapper import BaseUnwrapper
from bibliofabric.export.record import as_record

from .conftest import load_fixture


def test_document_maps_the_export_record():
    body = parse_search_response(
        ElementTree.fromstring(load_fixture("search_response.xml"))
    )
    doc = BaseUnwrapper().results(body)[0]
    work = Document.model_validate(doc)
    record = as_record(work)
    assert record.authors and record.authors[0].name == "Pieper, Dirk"
    assert record.type == "conference-paper"
    assert record.source == "base"
    assert record.source_id
