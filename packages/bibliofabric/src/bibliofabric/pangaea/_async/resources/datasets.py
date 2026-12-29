"""The DOI landing routes of PANGAEA: metadata, citations, and downloads.

Every dataset, published or not, has a landing at
``https://doi.pangaea.de/10.1594/PANGAEA.<number>``. The same URL answers
several representations, chosen by the ``Accept`` header or by a
``format`` parameter. This resource asks for the schema.org JSON-LD record
and for citations, and streams the renditions the record lists.
"""

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from bibliofabric import Resource, attached_request, unsupported_operation
from bibliofabric.exceptions import ConfigurationError, NotFoundError

from ...dialect import (
    CITATION_ACCEPT,
    CITATION_FORMATS,
    DATASET_DIALECT,
    JSONLD_ACCEPT,
    CitationFormat,
)
from ...ids import pangaea_number
from ...models import PangaeaDataset, PangaeaDistribution, downloadable_renditions


class DatasetsResource(Resource[PangaeaDataset]):
    """One dataset per request, read through its DOI landing.

    ``get()`` takes a PANGAEA number, the DOI in any case, or a DOI URL.
    The landing pages not: ``search``, ``iterate``, ``collect``, ``first``,
    ``count``, and ``batch_get`` raise; the search index behind
    ``client.metadata`` finds datasets.
    """

    path = "10.1594/PANGAEA"
    model = PangaeaDataset
    dialect = DATASET_DIALECT
    batch_size = 0

    search = unsupported_operation("search", use="client.metadata.search()")
    iterate = unsupported_operation("iterate", use="client.metadata.iterate()")
    collect = unsupported_operation("collect", use="client.metadata.collect()")
    first = unsupported_operation("first", use="client.metadata.first()")
    count = unsupported_operation("count", use="client.metadata.count()")
    batch_get = unsupported_operation("batch_get", use="get() per dataset")

    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> PangaeaDataset:
        """Return the JSON-LD record of one dataset.

        A number that names no dataset raises :class:`NotFoundError`; the
        landing then answers an HTML page titled "Dataset not found".
        Records that are not yet published answer a record without a DOI.

        Args:
            id: PANGAEA number, DOI, or DOI URL.
            select: Not supported by the landing; set raises.
            params: Extra query parameters of the landing.

        Raises:
            ConfigurationError: ``select`` is set, or ``id`` is not a
                PANGAEA dataset id.
        """
        if select is not None:
            raise ConfigurationError(
                f"{type(self).__name__} does not support field selection."
            )
        response = await self._client.request(
            "GET", self._item_path(id), params=params, headers={"Accept": JSONLD_ACCEPT}
        )
        body = self._client._parse_body(response)
        with self._unwrap_context(response):
            data = self._unwrapper.item(body)
        return self._validate(
            data, request=attached_request(response), response=response
        )

    async def citation(
        self, id: str | int, *, output_format: CitationFormat = "text"
    ) -> str:
        """Return the citation of one dataset in one style.

        ``output_format`` is ``"text"`` (one line), ``"bibtex"``, or
        ``"ris"``; the answer is the text of the file as the landing serves
        it under ``?format=citation_<style>``.
        """
        response = await self._client.request(
            "GET",
            self._item_path(id),
            params={"format": CITATION_FORMATS[output_format]},
            headers={"Accept": CITATION_ACCEPT[output_format]},
        )
        return response.text

    async def download(
        self,
        dataset: str | int | PangaeaDataset,
        rendition: PangaeaDistribution | str,
        dest: Path | str,
    ) -> Path:
        """Stream one rendition of a dataset to ``dest`` and return the path.

        ``dataset`` is a record from :meth:`get`, or an id the record is
        fetched for first. ``rendition`` is one of the
        :class:`~bibliofabric.pangaea.PangaeaDistribution` entries of the
        record, or the media type to pick (``"text/tab-separated-values"``
        for a table, ``"application/zip"`` for a publication series). The
        HTML view is never picked, because it is a page and not a download.
        An interrupted download leaves no partial file; the record declares
        no checksum, so nothing is checked afterwards.

        Raises:
            NotFoundError: The dataset has no rendition of that media type.
            AuthError: The dataset needs a login and no token is set; the
                landing answers 401 for a moratorium, a signup, or an
                unpublished record.
        """
        if not isinstance(dataset, PangaeaDataset):
            dataset = await self.get(dataset)
        chosen = self._rendition(dataset, rendition)
        accept = chosen.encoding_format or "*/*"
        return await self._client.download(
            chosen.content_url, dest, headers={"Accept": accept}
        )

    def _normalize_id(self, value: str) -> str:
        """Return the PANGAEA number; every id form normalizes to it."""
        return str(pangaea_number(value))

    def _item_path(self, id: str | int) -> str:
        """Return the DOI path of the landing, in upper case (lower case answers 301)."""
        return f"{self.path}.{self._normalize_id(str(id))}"

    @staticmethod
    def _rendition(
        dataset: PangaeaDataset, rendition: PangaeaDistribution | str
    ) -> PangaeaDistribution:
        """Return ``rendition``, or the downloadable rendition of that media type.

        Raises:
            NotFoundError: The dataset has no downloadable rendition of that media type.
        """
        if isinstance(rendition, PangaeaDistribution):
            return rendition
        offered = downloadable_renditions(dataset)
        for entry in offered:
            if entry.encoding_format == rendition:
                return entry
        offered_types = ", ".join(entry.encoding_format or "?" for entry in offered)
        raise NotFoundError(
            f"PANGAEA {dataset.number} has no rendition of type {rendition!r}"
            + (
                f"; it offers {offered_types}."
                if offered_types
                else "; it offers no download."
            )
        )


__all__ = ["DatasetsResource"]
