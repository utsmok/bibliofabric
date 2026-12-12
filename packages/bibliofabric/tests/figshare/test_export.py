"""The Figshare article adapter against a real article record."""

from bibliofabric.export.record import as_record
from bibliofabric.figshare import FigshareArticle

from .conftest import load_fixture


def test_article_maps_the_export_record():
    work = FigshareArticle.model_validate(load_fixture("article.json"))
    record = as_record(work)
    assert record.title and record.title.startswith("Phoenix")
    assert record.type == "dataset"
    assert record.year == 2026
    assert record.doi == "10.6084/m9.figshare.35160265.v1"
    assert len(record.authors) == 1
    assert record.source == "figshare"
    assert record.source_id == str(work.id)
