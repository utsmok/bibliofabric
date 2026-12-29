"""Client for the Figshare article endpoints: search, versions, files, downloads.

Figshare serves every item kind (datasets, figures, preprints, ...) through
the article routes; the kind travels in ``defined_type`` and
``item_type``. There is no ``/datasets`` route: the datasets are the
articles with ``item_type=3`` (:data:`ITEM_TYPE_IDS`).
"""

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, override
from urllib.parse import quote, urlsplit

from pydantic import BaseModel

from bibliofabric import (
    OnError,
    attached_request,
    unsupported_operation,
)
from bibliofabric.exceptions import (
    ConfigurationError,
    NotFoundError,
    ValidationError,
)
from bibliofabric.paging import Page

from ..dialect import ARTICLE_ORDER_FIELDS
from ..ids import doi_of, is_figshare_doi, normalize_id
from ..models import (
    FigshareArticle,
    FigshareArticleVersionRef,
    FigshareConfidentiality,
    FigshareEmbargo,
    FigshareFile,
)
from .resources import FigshareResource, validate_records

#: Entries per request of the file routes. Without ``page_size`` the route
#: answers 10 entries (article 8230757 answered 10 bare and 86 with
#: ``page_size=100`` on 2026-12-28); 100 is the size that check used.
_FILES_PAGE_SIZE = 100


class ArticlesResource(FigshareResource[FigshareArticle]):
    """Client for the public ``/articles`` endpoints.

    ``search``, ``iterate``, and ``collect`` read the POST body of
    ``/articles/search``; :meth:`latest` walks the plain ``GET /articles``
    list. ``count()`` is unsupported: Figshare answers bare JSON arrays and
    reports no totals anywhere.
    """

    path = "articles"
    model = FigshareArticle
    batch_size = 0
    order_fields = ARTICLE_ORDER_FIELDS
    search_method = "POST"

    @override
    def _search_path(self, query: str | None) -> str:
        del query
        return f"{self.path.rstrip('/')}/search"

    @override
    def _normalize_id(self, value: str) -> str:
        """Return the bare numeric id behind ``value`` (id, DOI, or URL)."""
        return normalize_id(value)

    @override
    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> FigshareArticle:
        """Fetch one article; 404 raises :class:`NotFoundError`.

        The DOI of an institutional portal (``10.25387/g3.8230757``) names
        its article through the item id alone, and the public API serves it
        on the default base URL. Any DOI with a group of five digits at the
        end reads as such an id, so the article must name the DOI back.
        When it names another DOI, the client raises
        :class:`NotFoundError`: the DOI belongs to another item, or to no
        Figshare item at all.

        A DOI that names no id resolves through ``GET /articles?doi=``
        (``10.4121/uuid:<uuid>``, the older spelling of a 4TU.ResearchData
        DOI). That lookup matches the DOI exactly, so the DOI is sent as
        spelled and once more in lower case.
        """
        resolved = await self._resolve_id(id)
        article = await super().get(resolved, select=select, params=params)
        doi = doi_of(id)
        if doi is not None and not is_figshare_doi(doi):
            found = doi_of(article.doi or "")
            if found != doi:
                raise NotFoundError(
                    f"Figshare article {article.id} carries the DOI "
                    f"{article.doi!r}, not {doi!r}: the DOI does not name "
                    "this article."
                )
        return article

    async def _resolve_id(self, id: str | int) -> str | int:
        """Return the path id behind ``id``, asking the DOI lookup when the DOI names none."""
        text = str(id).strip()
        try:
            return self._normalize_id(text)
        except ConfigurationError:
            doi = doi_of(text)
            if doi is None:
                raise
        if "://" in text:
            text = urlsplit(text).path.strip("/")
        for spelling in dict.fromkeys((text, text.lower())):
            page = await self._list_page(
                self.path, model=self.model, params={"doi": spelling}
            )
            for row in page.results:
                # api.figshare.com answers 400 to a UUID path, so the numeric id wins.
                item_id = row.id or row.uuid
                if item_id is not None and doi_of(row.doi or "") == doi:
                    return item_id
        raise NotFoundError(f"No Figshare article carries the DOI {doi!r}.")

    count = unsupported_operation(
        "count",
        use="iterate() over the pages and count client-side; "
        "Figshare reports no totals",
    )

    async def latest(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        sort: str | None = None,
        page: int | None = None,
        page_size: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[FigshareArticle]:
        """Fetch one page of the newest public articles (``GET /articles``).

        Accepts the same filters as :meth:`search`; ``sort`` takes one of
        :data:`ARTICLE_ORDER_FIELDS` with an optional ``:asc`` or ``:desc``.
        """
        return await self._list_page(
            self.path,
            model=self.model,
            filters=filters,
            sort=sort,
            page=page,
            page_size=page_size,
            on_error=on_error,
            failures=failures,
            params=params,
        )

    async def versions(
        self,
        id: str | int,
        *,
        page: int | None = None,
        page_size: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[FigshareArticleVersionRef]:
        """List the versions of one item, newest first.

        Each entry carries the ``version`` number and the API URL of that
        version; fetch the full record with :meth:`version`.
        """
        return await self._list_page(
            self._version_path(id),
            model=FigshareArticleVersionRef,
            page=page,
            page_size=page_size,
            on_error=on_error,
            failures=failures,
            params=params,
        )

    async def version(self, id: str | int, version: int) -> FigshareArticle:
        """Fetch one published version of an item as a full record."""
        response = await self._client.request(
            "GET", f"{self._version_path(id)}/{quote(str(version), safe='')}"
        )
        return await self._validate_one(FigshareArticle, response)

    async def files(self, id: str | int) -> list[FigshareFile]:
        """List the files of one item, across every page.

        Returns the full listing; the ``files`` list embedded in a record
        answer is the same shape.
        """
        return await self._list_files(self._files_path(id))

    async def file(self, id: str | int, file_id: str | int) -> FigshareFile:
        """Fetch one file entry (metadata, no download)."""
        response = await self._client.request(
            "GET", f"{self._files_path(id)}/{quote(str(file_id), safe='')}"
        )
        return await self._validate_one(FigshareFile, response)

    async def download(self, id: str | int, dest: Path | str) -> Path:
        """Stream every file of an item (as one archive) to ``dest``.

        The route answers a redirect to ``ndownloader.figshare.com``, which
        the core download follows to the storage host.
        """
        return await self._client.download(
            self._item_path(id) + "/download", dest, headers={"Accept": "*/*"}
        )

    async def download_version(
        self, id: str | int, version: int, dest: Path | str
    ) -> Path:
        """Stream one published version of an item to ``dest``."""
        path = f"{self._version_path(id)}/{quote(str(version), safe='')}/download"
        return await self._client.download(path, dest, headers={"Accept": "*/*"})

    async def download_file(self, file_id: str | int, dest: Path | str) -> Path:
        """Stream one file to ``dest`` by its file id.

        ``file_id`` is the id of an entry from :meth:`files`. The route
        answers a redirect chain across ``ndownloader.figshare.com`` to the
        storage host, which the core download follows.
        """
        path = f"file/download/{quote(str(file_id), safe='')}"
        return await self._client.download(path, dest, headers={"Accept": "*/*"})

    async def version_files(self, id: str | int, version: int) -> list[FigshareFile]:
        """List the files of one published version."""
        path = f"{self._version_path(id)}/{quote(str(version), safe='')}/files"
        return await self._list_files(path)

    async def embargo(self, id: str | int, version: int) -> FigshareEmbargo:
        """Fetch the embargo details of one published version."""
        response = await self._client.request(
            "GET",
            f"{self._version_path(id)}/{quote(str(version), safe='')}/embargo",
        )
        return await self._validate_one(FigshareEmbargo, response)

    async def confidentiality(
        self, id: str | int, version: int
    ) -> FigshareConfidentiality:
        """Fetch the confidentiality details of one published version."""
        response = await self._client.request(
            "GET",
            f"{self._version_path(id)}/{quote(str(version), safe='')}/confidentiality",
        )
        return await self._validate_one(FigshareConfidentiality, response)

    def _version_path(self, id: str | int) -> str:
        return f"{self._item_path(id)}/versions"

    def _files_path(self, id: str | int) -> str:
        return f"{self._item_path(id)}/files"

    async def _list_files(self, path: str) -> list[FigshareFile]:
        """Read every page of the bare file array that ``path`` answers.

        The route answers 10 entries per request unless ``page_size`` says
        otherwise, so the walk asks for :data:`_FILES_PAGE_SIZE` entries a
        page and stops at the first page that is short or empty. The walk
        has no page cap on purpose: a cap would cut the listing again for
        any item with more files than the cap covers.
        """
        files: list[FigshareFile] = []
        page = 1
        while True:
            response = await self._client.request(
                "GET", path, params={"page_size": _FILES_PAGE_SIZE, "page": page}
            )
            body = self._client._parse_body(response)
            request = attached_request(response)
            if not isinstance(body, list):
                raise ValidationError(
                    f"The file route answered {type(body).__name__} instead of a "
                    "JSON array.",
                    raw=body,
                    error=ValueError("expected a JSON array of file entries"),
                    model_name=FigshareFile.__name__,
                    request=request,
                    response=response,
                )
            files.extend(
                validate_records(
                    body,
                    FigshareFile,
                    resource=self,
                    on_error="raise",
                    failures=None,
                    request=request,
                    response=response,
                )
            )
            if len(body) < _FILES_PAGE_SIZE:
                return files
            page += 1


__all__ = ["ArticlesResource"]
