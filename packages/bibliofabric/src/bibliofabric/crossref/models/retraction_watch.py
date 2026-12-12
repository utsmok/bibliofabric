"""Row model for the Retraction Watch CSV export."""

from .base import EntityModel

__all__ = ["RetractionWatchRecord"]


class RetractionWatchRecord(EntityModel):
    """One row of the Retraction Watch CSV that Crossref publishes.

    The parser in :mod:`bibliofabric.crossref.retraction_watch` maps the
    CSV columns onto these fields: semicolon-separated columns arrive as
    lists, DOI columns are normalized to bare lower-case DOIs, and a
    PubMed ID cell of ``0`` (the export's placeholder for "none") becomes
    ``None``. ``record_id`` is the Retraction Watch database id; it matches
    the ``record-id`` that ``source: retraction-watch`` entries carry in a
    work's ``updated-by`` list. ``paywalled`` maps the cells ``Yes`` and
    ``No`` to ``True`` and ``False``; ``Unknown`` and empty cells map to
    ``None``. ``reasons`` is the ``Reason`` cell split on ``;`` with empty
    parts dropped and each part's leading ``+`` (the export's "reason
    applies" marker) stripped. The date fields keep the export's
    ``m/d/yyyy 0:00`` text, because the export spells that format nowhere
    and parsing it here would guess.
    """

    record_id: str
    title: str | None = None
    subjects: list[str] = []
    institutions: list[str] = []
    journal: str | None = None
    publisher: str | None = None
    country: str | None = None
    authors: list[str] = []
    urls: list[str] = []
    article_types: list[str] = []
    retraction_date: str | None = None
    retraction_doi: str | None = None
    retraction_pubmed_id: str | None = None
    original_paper_date: str | None = None
    original_paper_doi: str | None = None
    original_paper_pubmed_id: str | None = None
    retraction_nature: str | None = None
    reasons: list[str] = []
    paywalled: bool | None = None
    notes: str | None = None
