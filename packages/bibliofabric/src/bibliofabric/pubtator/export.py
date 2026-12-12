"""Export adapter: PubTator 3 search hits as source-neutral export records."""

from bibliofabric.export import ExportAuthor, ExportRecord, as_record

from .models import SearchDocument


@as_record.register
def _(document: SearchDocument) -> ExportRecord:
    return ExportRecord(
        title=document.title,
        type="article",
        authors=tuple(ExportAuthor(name=name) for name in document.authors),
        year=document.date.year if document.date else None,
        date=document.date.date().isoformat() if document.date else None,
        venue=document.journal,
        doi=document.doi,
        pmid=str(document.pmid) if document.pmid is not None else None,
        source="pubtator",
        source_id=document.id,
    )


__all__: list[str] = []
