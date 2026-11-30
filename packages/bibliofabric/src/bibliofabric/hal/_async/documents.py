"""Client for HAL document search and document lookups."""

import re
from collections.abc import Mapping, Sequence
from typing import Any, override

from bibliofabric.exceptions import ConfigurationError, NotFoundError
from bibliofabric.ids import is_doi, normalize_doi

from ..models import HalDocument
from .resources import HAL_DIALECT, HalResource

#: Public HAL identifiers, for example ``hal-03923934`` or ``tel-00999994``.
_HAL_ID_RE = re.compile(r"[a-z0-9]+-\d+")


def document_query(id: str | int) -> str:
    """Build the Solr query that addresses one document id.

    Accepts a bare ``docid`` (``3923934``), a HAL identifier
    (``hal-03923934``), a DOI, or a record URL (the last path segment is
    used, its ``v<n>`` version suffix dropped).
    """
    text = str(id).strip()
    if not text:
        raise ConfigurationError("A document id must be non-empty.")
    if "://" in text:
        segment = text.rstrip("/").rsplit("/", 1)[-1]
        text = re.sub(r"v\d+$", "", segment)
    if is_doi(text):
        return f'doiId_s:"{normalize_doi(text)}"'
    if _HAL_ID_RE.fullmatch(text):
        return f'halId_s:"{text}"'
    if text.isdigit():
        return f"docid:{text}"
    raise ConfigurationError(
        f"{text!r} is not a HAL document id (docid, HAL identifier, DOI, or "
        "record URL). Search free text with search(query=...) instead."
    )


class DocumentsResource(HalResource[HalDocument]):
    """Client for the ``/search/`` document index.

    ``search``, ``iterate``, ``collect``, ``first``, and ``count`` come from
    the framework; ``iterate`` walks the result set with Solr ``cursorMark``
    tokens and sorts on ``docid asc`` unless the caller sorts otherwise.
    ``batch_get`` ORs ids into one ``docid``/``halId_s``/``doiId_s`` query;
    pass ``field=`` with a model attribute name (``docid``, ``hal_id``, or
    ``doi``).
    """

    path = "search/"
    model = HalDocument
    dialect = HAL_DIALECT
    batch_size = 100
    default_fields = (
        "docid",
        "halId_s",
        "uri_s",
        "label_s",
        "title_s",
        "abstract_s",
        "en_title_s",
        "en_abstract_s",
        "authFullName_s",
        "authFirstName_s",
        "authLastName_s",
        "authIdHal_s",
        "authORCIDIdExt_s",
        "docType_s",
        "submitType_s",
        "language_s",
        "keyword_s",
        "domain_s",
        "primaryDomain_s",
        "doiId_s",
        "openAccess_bool",
        "inPress_bool",
        "version_i",
        "status_i",
        "audience_s",
        "fileMain_s",
        "files_s",
        "fileLicenses_s",
        "collCode_s",
        "collName_s",
        "labStructName_s",
        "labStructAcronym_s",
        "journalTitle_s",
        "journalIssn_s",
        "journalEissn_s",
        "journalPublisher_s",
        "journalId_i",
        "volume_s",
        "page_s",
        "producedDate_s",
        "producedDateY_i",
        "publicationDate_s",
        "publicationDateY_i",
        "submittedDate_s",
        "submittedDateY_i",
        "modifiedDate_s",
    )

    @override
    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> HalDocument:
        """Fetch one document by docid, HAL identifier, DOI, or record URL.

        A HAL identifier without a version suffix matches the newest record
        of that identifier; ``404``-less upstream answers with zero results
        raise :class:`NotFoundError`.
        """
        page = await self.search(
            query=document_query(id), select=select, page_size=1, params=params
        )
        if not page.results:
            raise NotFoundError(f"HAL has no document for id {id!r}.")
        return page.results[0]

    @override
    async def exists(self, id: str | int) -> bool:
        """Return ``True`` when a document matches the id."""
        return await self.count(query=document_query(id)) > 0

    async def by_doi(
        self,
        doi: str,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> list[HalDocument]:
        """Return the documents that carry ``doi`` (records can share a DOI)."""
        text = doi.strip()
        if not is_doi(text):
            raise ConfigurationError(f"{doi!r} is not a DOI.")
        page = await self.search(
            query=f'doiId_s:"{normalize_doi(text)}"', select=select, params=params
        )
        return page.results

    @override
    def _build_batch_params(self, field: str, values: Sequence[str]) -> dict[str, Any]:
        """OR the ids of one chunk into a single Solr query."""
        joined = " OR ".join(values)
        return {"q": f"{field}:({joined})"}


__all__ = ["DocumentsResource", "document_query"]
