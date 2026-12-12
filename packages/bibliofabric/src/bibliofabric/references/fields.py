"""Pull the comparable fields out of Crossref and OpenAlex work models.

Adapters raise nothing for missing fields; they map what the record has and
leave the rest empty.
"""

from __future__ import annotations

from bibliofabric.crossref.models import Work as CrossrefWork
from bibliofabric.ids import normalize_doi
from bibliofabric.openalex.models import Work as OpenAlexWork

from .models import ReferenceInput, WorkFields, family_names


def crossref_fields(work: CrossrefWork) -> WorkFields:
    """Return the comparable fields of a Crossref work."""
    year = _crossref_year(work)
    return WorkFields(
        source="crossref",
        doi=normalize_doi(work.doi) if work.doi else None,
        title=work.title[0] if work.title else None,
        authors=family_names(
            author.family or author.name or "" for author in work.author
        ),
        year=year,
        venue=work.container_title[0] if work.container_title else None,
        volume=work.volume or None,
        pages=work.page or None,
    )


def openalex_fields(work: OpenAlexWork) -> WorkFields:
    """Return the comparable fields of an OpenAlex work."""
    venue = None
    if work.primary_location is not None and work.primary_location.source is not None:
        venue = work.primary_location.source.display_name
    return WorkFields(
        source="openalex",
        doi=normalize_doi(work.doi) if work.doi else None,
        title=work.title,
        authors=family_names(
            authorship.raw_author_name
            or (authorship.author.display_name if authorship.author else "")
            or ""
            for authorship in work.authorships
        ),
        year=work.publication_year,
        venue=venue,
    )


def reference_fields(reference: ReferenceInput) -> WorkFields:
    """Return the reference's own claims in the same shape as a source record."""
    return WorkFields(
        source="reference",
        doi=reference.doi,
        title=reference.title,
        authors=family_names(reference.authors),
        year=reference.year,
        venue=reference.venue,
        volume=reference.volume,
        pages=reference.pages,
    )


def _crossref_year(work: CrossrefWork) -> int | None:
    """Return the first year of the ``issued`` date, when present."""
    if work.issued is None:
        return None
    parts = work.issued.date_parts
    if not parts or not parts[0]:
        return None
    return parts[0][0]


__all__ = ["crossref_fields", "openalex_fields", "reference_fields"]
