"""The datasets of Science Data Bank: resolve a DOI, list a file tree, download.

The listing walks the tree the website shows: rooted at ``/<version>``, one
folder per POST, paged by ``lastIndex``. Every request is anonymous. The DOI
resolution reads DataCite, because the repository's own dataset routes answer
``PERMISSION NO ACCESS`` without a login.
"""

import hashlib
from pathlib import Path
from typing import Any
from urllib.parse import quote

from bibliofabric import BaseApiClient, attached_request, validate_model
from bibliofabric.exceptions import APIError, ConfigurationError, NotFoundError
from bibliofabric.ids import normalize_doi

from ...dialect import DATACITE_DOI_URL, LISTING_PATH, PAGE_SIZE, SUCCESS_CODE
from ...ids import (
    is_sciencedatabank_doi,
    listing_version,
    next_version,
    parse_dataset_reference,
)
from ...models import DatasetHeader, FileEntry, ListingEnvelope


class DatasetsResource:
    """Resolve, list, and download the datasets of Science Data Bank."""

    def __init__(self, client: BaseApiClient, download_base_url: str) -> None:
        self._client = client
        self._download_base_url = download_base_url

    async def resolve(self, doi: str) -> DatasetHeader:
        """Return the header of the dataset behind ``doi``.

        The header's ``dataset_id`` and ``listing_version`` are what
        :meth:`files` takes. The DOI record is read from DataCite, which
        holds every ``10.57760/sciencedb.`` DOI; the ``10.11922`` DOIs are
        registered as Handles outside DataCite and answer ``NotFoundError``.

        Raises:
            ConfigurationError: ``doi`` is not a Science Data Bank DOI.
            NotFoundError: DataCite has no record for ``doi``, or the record's
                landing URL names no dataSetId.
        """
        text = doi.strip()
        if not is_sciencedatabank_doi(text):
            raise ConfigurationError(
                f"{doi!r} is not a Science Data Bank DOI "
                "(10.57760/sciencedb... or 10.11922/sciencedb...)."
            )
        normalized = normalize_doi(text)
        response = await self._client.request(
            "GET", f"{DATACITE_DOI_URL}/{quote(normalized, safe='/')}"
        )
        body = self._client._parse_body(response)
        header = validate_model(
            DatasetHeader,
            _attributes(body),
            request=attached_request(response),
            response=response,
        )
        if header.dataset_id is None:
            raise NotFoundError(
                f"The landing URL of {normalized} names no dataSetId: {header.url!r}",
                body=body,
                request=attached_request(response),
                response=response,
            )
        return header

    async def files(
        self, dataset_id: str, *, version: str | None = None
    ) -> list[FileEntry]:
        """Return every entry of one dataset version: folders and files.

        ``dataset_id`` is a dataSetId or a landing URL that names one.
        ``version`` picks the version (``V2``, also spelled ``2`` or
        ``2.0.0``); ``None`` takes the version of the URL, and when the URL
        names none it lists ``V1``, ``V2``, and so on and keeps the last
        version that has entries, one request per version. A missing dataset
        or a wrong version answers an empty list, not an error.

        Raises:
            ConfigurationError: ``dataset_id`` is a DOI or names no id.
            NotFoundError: ``version`` is ``None`` and ``V1`` lists nothing.
            APIError: The listing answers a code other than 20000.
        """
        resolved_id, resolved_version = await self._resolve_version(dataset_id, version)
        return await self._walk(resolved_id, resolved_version)

    async def download(
        self,
        file: FileEntry | str,
        dest: Path | str,
        *,
        dataset_id: str | None = None,
        version: str | None = None,
    ) -> Path:
        """Stream one file to ``dest`` and return the path.

        ``file`` is a :class:`~bibliofabric.sciencedatabank.FileEntry` from
        :meth:`files`, or a path of the dataset (``/V1/README.md`` or
        ``README.md``) together with ``dataset_id`` and, when the latest is
        not meant, ``version``; a path costs a walk of the tree to find its
        entry. When the entry declares an md5, the file is checked against it
        after the download; a file that does not match is removed and raises.

        Raises:
            APIError: The downloaded file does not match the declared md5.
            ConfigurationError: ``file`` is a folder, a link, or a path
                without ``dataset_id``.
            NotFoundError: The tree has no entry at ``file``.
        """
        if isinstance(file, FileEntry):
            entry = file
        else:
            if dataset_id is None:
                raise ConfigurationError(
                    "A path names a file only together with dataset_id=; "
                    "pass the dataSetId of its dataset."
                )
            entry = await self._find(dataset_id, version, file)
        if not entry.is_file or entry.id is None:
            raise ConfigurationError(
                f"{entry.path!r} is not a stored file of the dataset "
                "(folders and links have no download)."
            )
        url = f"{self._download_base_url}?fileId={entry.id}"
        path = await self._client.download(url, dest)
        md5 = entry.md5
        if md5 is None:
            return path
        with path.open("rb") as handle:
            digest = hashlib.file_digest(handle, "md5").hexdigest()
        if digest != md5:
            path.unlink(missing_ok=True)
            raise APIError(
                f"Downloaded {entry.path!r} does not match the md5 its listing "
                f"declares ({md5}); the file has {digest}. It was removed."
            )
        return path

    async def _resolve_version(
        self, dataset_id: str, version: str | None
    ) -> tuple[str, str]:
        """Return the dataSetId and the listing version to read."""
        parsed_id, url_version = parse_dataset_reference(dataset_id)
        chosen = listing_version(version) or url_version
        if chosen is not None:
            return parsed_id, chosen
        return parsed_id, await self._latest_version(parsed_id)

    async def _latest_version(self, dataset_id: str) -> str:
        """Return the last version from ``V1`` upward that lists entries.

        Raises:
            NotFoundError: ``V1`` lists nothing.
        """
        latest: str | None = None
        version = "V1"
        while True:
            if not await self._page(dataset_id, version, f"/{version}", 0):
                break
            latest = version
            following = next_version(version)
            assert following is not None
            version = following
        if latest is None:
            raise NotFoundError(
                f"Science Data Bank lists no files for dataSetId {dataset_id}."
            )
        return latest

    async def _walk(self, dataset_id: str, version: str) -> list[FileEntry]:
        """Return every entry of the tree, breadth-first from ``/<version>``."""
        entries: list[FileEntry] = []
        root = f"/{version}"
        pending = [root]
        seen = {root}
        while pending:
            path = pending.pop(0)
            for entry in await self._children(dataset_id, version, path):
                entries.append(entry)
                # A folder the listing repeats would loop the walk.
                if entry.dir and entry.path and entry.path not in seen:
                    seen.add(entry.path)
                    pending.append(entry.path)
        return entries

    async def _children(
        self, dataset_id: str, version: str, path: str
    ) -> list[FileEntry]:
        """Return every page of one folder, in listing order."""
        entries: list[FileEntry] = []
        while True:
            batch = await self._page(dataset_id, version, path, len(entries))
            entries.extend(batch)
            if len(batch) < PAGE_SIZE:
                return entries

    async def _page(
        self, dataset_id: str, version: str, path: str, last_index: int
    ) -> list[FileEntry]:
        """Send one listing request and return its entries.

        Raises:
            APIError: The envelope carries a code other than 20000.
        """
        response = await self._client.request(
            "POST",
            LISTING_PATH,
            json={
                "dataSetId": dataset_id,
                "version": version,
                "path": path,
                "lastIndex": last_index,
                "pageSize": PAGE_SIZE,
            },
            retry=True,
        )
        body = self._client._parse_body(response)
        if isinstance(body, dict) and body.get("code") != SUCCESS_CODE:
            raise APIError(
                "Science Data Bank answered code "
                f"{body.get('code')!r} ({body.get('messageEn') or body.get('message')}) "
                f"for the listing of {path!r} in {version} of dataSetId {dataset_id}.",
                body=body,
                request=attached_request(response),
                response=response,
            )
        envelope = validate_model(
            ListingEnvelope,
            body,
            request=attached_request(response),
            response=response,
        )
        return envelope.data or []

    async def _find(self, dataset_id: str, version: str | None, path: str) -> FileEntry:
        """Return the entry at ``path`` (full or relative to the version root)."""
        resolved_id, resolved_version = await self._resolve_version(dataset_id, version)
        wanted = path.strip()
        candidates = {wanted, f"/{resolved_version}/{wanted.lstrip('/')}"}
        for entry in await self._walk(resolved_id, resolved_version):
            if entry.path in candidates:
                return entry
        raise NotFoundError(
            f"Version {resolved_version} of dataSetId {resolved_id} has no "
            f"entry at {wanted!r}."
        )


def _attributes(body: Any) -> Any:
    """Return the ``attributes`` of a DataCite JSON:API record, or ``body``.

    A body without that shape fails validation as a header, so the raw
    payload stays attached to the raised error.
    """
    if isinstance(body, dict) and isinstance(body.get("data"), dict):
        attributes = body["data"].get("attributes")
        if attributes is not None:
            return attributes
    return body


__all__ = ["DatasetsResource"]
