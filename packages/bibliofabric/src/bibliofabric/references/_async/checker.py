"""Reference checking over the Crossref, OpenAlex, and DOI clients.

``scripts/unasync.py`` generates the sync twin of this module; it defines
functions only, so the twin keeps the same names.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Iterable

from bibliofabric.concurrency import run_bounded
from bibliofabric.crossref import CrossrefClient
from bibliofabric.doi import DoiClient
from bibliofabric.exceptions import NotFoundError
from bibliofabric.export import as_record, to_bibtex
from bibliofabric.openalex import OpenAlexClient

from ..fields import WorkFields, crossref_fields, openalex_fields, reference_fields
from ..matching import accepts, compare, score, title_similarity
from ..models import ReferenceInput, parse_citation
from ..results import (
    CheckedBibtex,
    FieldDiscrepancy,
    ReferenceCheck,
    SourceMatch,
    worst_label,
)

logger = logging.getLogger(__name__)

#: How many references resolve at once by default.
DEFAULT_CONCURRENCY = 4

#: How many search candidates each bibliographic source contributes.
_SEARCH_PAGE_SIZE = 5

_SOURCE_DOI = "doi"
_SOURCE_CROSSREF = "crossref"
_SOURCE_OPENALEX = "openalex"


async def check_references(
    refs: Iterable[ReferenceInput | str],
    *,
    crossref: CrossrefClient | None = None,
    openalex: OpenAlexClient | None = None,
    doi: DoiClient | None = None,
    concurrency: int = DEFAULT_CONCURRENCY,
) -> list[ReferenceCheck]:
    """Check every reference against Crossref, OpenAlex, and the DOI proxy.

    Each reference is resolved in parallel, at most ``concurrency`` at a
    time. A reference with a DOI is resolved through the DOI proxy and
    looked up by DOI in both metadata sources; a reference with a title is
    matched by bibliographic search in Crossref and by title search in
    OpenAlex, and the best-scoring candidate of each source counts as the
    match. The result per reference carries the status, the major or minor
    label, the per-source matches, and the disagreeing fields.

    Strings in ``refs`` are parsed with :func:`parse_citation`. The clients
    are built from default settings when not passed, and only those built
    here are closed. Throttling and other API failures surface as a result
    with status ``"error"`` and the exception attached, never as
    ``not_found``.
    """
    inputs = [
        item if isinstance(item, ReferenceInput) else parse_citation(item)
        for item in refs
    ]
    owned: list[CrossrefClient | OpenAlexClient | DoiClient] = []
    if crossref is None:
        crossref = CrossrefClient()
        owned.append(crossref)
    if openalex is None:
        openalex = OpenAlexClient()
        owned.append(openalex)
    if doi is None:
        doi = DoiClient()
        owned.append(doi)

    async def check_one(reference: ReferenceInput) -> ReferenceCheck:
        try:
            return await _check_reference(reference, crossref, openalex, doi)
        except Exception as error:  # any client failure is a result, not a crash
            logger.info(
                "reference check failed for %s: %r",
                reference.doi or reference.title,
                error,
            )
            return ReferenceCheck(
                reference=reference, status="error", label=None, error=error
            )

    try:
        return await run_bounded(check_one, inputs, concurrency)
    finally:
        for client in owned:
            await client.aclose()


async def checked_bibtex(
    doi: str,
    *,
    crossref: CrossrefClient | None = None,
    openalex: OpenAlexClient | None = None,
) -> CheckedBibtex:
    """Build a BibTeX entry for a DOI and report what OpenAlex disputes.

    The entry comes from the Crossref record through the export writers
    (:func:`bibliofabric.export.to_bibtex`). The record is then compared
    with the OpenAlex record of the same DOI, and every disagreement is
    listed with its severity: the DOI, title, or authors are major; the
    venue and the year are minor. A DOI without an OpenAlex record adds a
    minor discrepancy instead of failing the check. A DOI without a
    Crossref record raises :class:`NotFoundError`, because without it there
    is no entry to build.
    """
    owned: list[CrossrefClient | OpenAlexClient] = []
    if crossref is None:
        crossref = CrossrefClient()
        owned.append(crossref)
    if openalex is None:
        openalex = OpenAlexClient()
        owned.append(openalex)
    try:
        work = await crossref.works.get(doi)
        entry = to_bibtex([as_record(work)])
        expected = crossref_fields(work)
        found = await _fetch_openalex(openalex, expected.doi or doi)
        if found is None:
            discrepancies: tuple[FieldDiscrepancy, ...] = (
                FieldDiscrepancy(
                    "openalex_record", expected.doi or doi, None, "minor", "openalex"
                ),
            )
        else:
            discrepancies = compare(expected, found)
        return CheckedBibtex(entry, discrepancies, worst_label(discrepancies))
    finally:
        for client in owned:
            await client.aclose()


async def _check_reference(
    reference: ReferenceInput,
    crossref: CrossrefClient,
    openalex: OpenAlexClient,
    doi: DoiClient | None,
) -> ReferenceCheck:
    """Route one reference to the DOI path or the title-search path."""
    if reference.doi is not None:
        return await _check_by_doi(reference, crossref, openalex, doi)
    return await _check_by_title(reference, crossref, openalex)


async def _check_by_doi(
    reference: ReferenceInput,
    crossref: CrossrefClient,
    openalex: OpenAlexClient,
    doi: DoiClient | None,
) -> ReferenceCheck:
    """Resolve a DOI reference and compare it with both metadata records."""
    sources: list[SourceMatch] = []
    if doi is not None:
        try:
            await doi.resolve(reference.doi or "")
            sources.append(SourceMatch(source=_SOURCE_DOI, matched=True))
        except NotFoundError:
            sources.append(SourceMatch(source=_SOURCE_DOI, matched=False))
            return ReferenceCheck(
                reference=reference,
                status="not_found",
                label="major",
                sources=tuple(sources),
            )

    expected = reference_fields(reference)
    pairs = (
        (_SOURCE_CROSSREF, await _fetch_crossref(crossref, reference.doi or "")),
        (_SOURCE_OPENALEX, await _fetch_openalex(openalex, reference.doi or "")),
    )
    discrepancies: list[FieldDiscrepancy] = []
    for name, fields in pairs:
        if fields is None:
            sources.append(SourceMatch(source=name, matched=False))
            continue
        discrepancies.extend(compare(expected, fields))
        sources.append(
            SourceMatch(
                source=name, matched=True, record=fields, score=score(expected, fields)
            )
        )
    if not any(fields is not None for _, fields in pairs):
        return ReferenceCheck(
            reference=reference,
            status="not_found",
            label="major",
            sources=tuple(sources),
        )
    found = tuple(discrepancies)
    return ReferenceCheck(
        reference=reference,
        status="mismatch" if found else "verified",
        label=worst_label(found),
        sources=tuple(sources),
        discrepancies=found,
    )


async def _check_by_title(
    reference: ReferenceInput,
    crossref: CrossrefClient,
    openalex: OpenAlexClient,
) -> ReferenceCheck:
    """Search both sources bibliographically and keep the best candidate of each."""
    expected = reference_fields(reference)
    query = " ".join([*reference.authors, reference.title or ""])
    crossref_page = await crossref.works.search(
        params={"query.bibliographic": query}, page_size=_SEARCH_PAGE_SIZE
    )
    openalex_page = await openalex.works.search(
        query=reference.title or "", page_size=_SEARCH_PAGE_SIZE
    )
    sources: list[SourceMatch] = []
    discrepancies: list[FieldDiscrepancy] = []
    for name, fields in (
        (
            _SOURCE_CROSSREF,
            _best_candidate(expected, crossref_page.results, crossref_fields),
        ),
        (
            _SOURCE_OPENALEX,
            _best_candidate(expected, openalex_page.results, openalex_fields),
        ),
    ):
        if fields is None:
            sources.append(SourceMatch(source=name, matched=False))
            continue
        sources.append(
            SourceMatch(
                source=name, matched=True, record=fields, score=score(expected, fields)
            )
        )
        discrepancies.extend(compare(expected, fields))
    if not any(match.matched for match in sources):
        return ReferenceCheck(
            reference=reference,
            status="not_found",
            label="major",
            sources=tuple(sources),
        )
    found = tuple(discrepancies)
    return ReferenceCheck(
        reference=reference,
        status="mismatch" if found else "verified",
        label=worst_label(found),
        sources=tuple(sources),
        discrepancies=found,
    )


def _best_candidate[E](
    expected: WorkFields,
    entries: Iterable[E],
    extract: Callable[[E], WorkFields],
) -> WorkFields | None:
    """Return the highest-scoring entry that passes the acceptance floor.

    ``extract`` pulls the comparable fields out of one entry; the entries
    are work models of one client, so one extractor fits the whole page.
    """
    best: tuple[float, WorkFields] | None = None
    for entry in entries:
        fields = extract(entry)
        value = score(expected, fields)
        title_score = title_similarity(expected.title or "", fields.title or "")
        if not accepts(value, title_score):
            continue
        if best is None or value > best[0]:
            best = (value, fields)
    return best[1] if best else None


async def _fetch_crossref(client: CrossrefClient, doi: str) -> WorkFields | None:
    """Return the Crossref record of a DOI, or ``None`` when the DOI is unknown."""
    try:
        return crossref_fields(await client.works.get(doi))
    except NotFoundError:
        return None


async def _fetch_openalex(client: OpenAlexClient, doi: str) -> WorkFields | None:
    """Return the OpenAlex record of a DOI, or ``None`` when it has none."""
    try:
        return openalex_fields(await client.works.get(doi))
    except NotFoundError:
        return None


__all__ = ["DEFAULT_CONCURRENCY", "check_references", "checked_bibtex"]
