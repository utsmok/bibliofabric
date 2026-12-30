"""Resource for the ``/publications/export/`` routes: BioC annotations."""

from __future__ import annotations

from collections.abc import Sequence
from http import HTTPStatus
from typing import TYPE_CHECKING, Any, Literal

import httpx

from bibliofabric import (
    APIError,
    NotFoundError,
    attached_request,
    validate_model,
)
from bibliofabric.concurrency import run_chunks
from bibliofabric.exceptions import ConfigurationError

from ..dialect import EXPORT_BATCH_SIZE
from ..models import BiocDocument, BiocExport

if TYPE_CHECKING:
    from .client import PubtatorClient

RawExportFormat = Literal["pubtator", "biocxml"]
"""The plaintext export formats besides BioC JSON."""


class ExportResource:
    """BioC annotations of publications through ``/publications/export/``.

    The route exports one publication per PMID; ``full=True`` adds the PMC
    full text (all section types, 170 passages for a typical article) where
    PMC has a copy, abstract-only documents answer two passages. The API
    takes PMIDs only: a request that carries ``pmcids`` without ``pmids``
    answers HTTP 400, so address PMC full text through ``full=True`` on the
    PMID.
    """

    def __init__(self, client: PubtatorClient) -> None:
        """Build the resource over an owning :class:`PubtatorClient`."""
        self._client = client

    async def get(self, id: str, *, full: bool = False) -> BiocDocument:
        """Return the BioC JSON document of one PMID.

        A PMID that PubTator has no annotations for raises
        :class:`bibliofabric.exceptions.NotFoundError`.
        """
        if isinstance(id, int):
            id = str(id)
        try:
            documents = await self.by_ids([id], full=full)
        except APIError as error:
            if error.status_code != HTTPStatus.BAD_REQUEST:
                raise
            raise NotFoundError(
                f"PubTator 3 answered no document for PMID {id}: upstream "
                "rejects the whole request when one id is unknown."
            ) from error
        if not documents:
            raise NotFoundError(f"PubTator 3 answered no document for PMID {id}.")
        return documents[0]

    async def by_ids(
        self,
        ids: Sequence[str | int],
        *,
        full: bool = False,
        concurrency: int | None = None,
    ) -> list[BiocDocument]:
        """Return the BioC JSON documents of ``ids``, one request per 100 ids.

        Documents come back sorted by PMID, not in the order of ``ids``.
        Upstream asks callers to serialize their calls, so chunks run one at a
        time unless ``concurrency`` raises that for this call. Upstream rejects a whole
        request when any id in it is unknown, so one stale PMID fails its
        whole chunk with :class:`bibliofabric.exceptions.APIError`; there is
        no per-id error report.
        """
        if isinstance(ids, str):
            raise ConfigurationError(
                "ids must be a sequence of PMIDs, not a bare string; pass [id] instead."
            )
        chunks = [
            ids[start : start + EXPORT_BATCH_SIZE]
            for start in range(0, len(ids), EXPORT_BATCH_SIZE)
        ]

        async def fetch_chunk(chunk: Sequence[str | int]) -> list[BiocDocument]:
            response = await self._client.request(
                "GET",
                "publications/export/biocjson",
                params=self._params(",".join(str(id) for id in chunk), full=full),
            )
            return self._parse(response)

        chunk_documents = await run_chunks(
            fetch_chunk,
            chunks,
            concurrency=concurrency,
            default_concurrency=1,
        )
        return [document for group in chunk_documents for document in group]

    async def raw(
        self,
        ids: Sequence[str | int],
        output_format: RawExportFormat = "pubtator",
        *,
        full: bool = False,
    ) -> str:
        """Return one plaintext export of ``ids`` as a string.

        ``output_format="pubtator"`` is the tagged PubTator plaintext
        (``pmid|t|title`` lines) and ``output_format="biocxml"`` the BioC
        XML document set. Upstream ignores ``full=True`` for the pubtator
        format, so it always answers abstracts.
        """
        if output_format not in ("pubtator", "biocxml"):
            raise ConfigurationError(
                f"output_format must be 'pubtator' or 'biocxml', got {output_format!r}."
            )
        if isinstance(ids, str):
            raise ConfigurationError(
                "ids must be a sequence of PMIDs, not a bare string; pass [id] instead."
            )
        if not ids:
            return ""
        response = await self._client.request(
            "GET",
            f"publications/export/{output_format}",
            params=self._params(",".join(str(id) for id in ids), full=full),
        )
        return response.text

    def _params(self, joined_ids: str, *, full: bool) -> dict[str, Any]:
        """Build the query parameters of one export request."""
        params: dict[str, Any] = {"pmids": joined_ids}
        if full:
            params["full"] = "true"
        return params

    def _parse(self, response: httpx.Response) -> list[BiocDocument]:
        """Validate one BioC JSON answer body into documents."""
        body = self._client._parse_body(response)
        export = validate_model(
            BiocExport,
            body,
            request=attached_request(response),
            response=response,
        )
        return list(export.documents)


__all__ = ["ExportResource", "RawExportFormat"]
