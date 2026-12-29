"""The per-record routes of the PMC Open Access Subset Open Data bucket.

An article in PMC has one folder per version, ``PMC<n>.<version>/``, that
holds the JATS XML, the text, the PDF, and the media files the licence
allows. The same metadata lives as a manifest under ``metadata/``. Every
request is anonymous.
"""

import hashlib
import re
from pathlib import Path

from bibliofabric import (
    BaseApiClient,
    attached_request,
    decode_xml,
    validate_model,
)
from bibliofabric.exceptions import APIError, ConfigurationError, NotFoundError

from ...ids import pmcid_number
from ...models import ArticleManifest, ObjectInfo
from ...s3 import (
    ListObjectsPage,
    metadata_key,
    parse_list_objects,
    split_object_source,
    version_prefix,
    versions_prefix,
)


class OpenDataResource:
    """The versions, objects, manifests, and downloads of one article."""

    def __init__(self, client: BaseApiClient) -> None:
        self._client = client

    async def versions(self, pmcid: str) -> list[int]:
        """Return the version numbers of ``pmcid`` in the bucket, ascending.

        An article that is not in the bucket returns an empty list.

        Raises:
            ConfigurationError: ``pmcid`` is not a PMCID.
        """
        number = pmcid_number(pmcid)
        pattern = re.compile(rf"^PMC{number}\.(\d+)/$")
        versions: set[int] = set()
        token: str | None = None
        while True:
            params: dict[str, str] = {
                "list-type": "2",
                "prefix": versions_prefix(number),
                "delimiter": "/",
            }
            if token is not None:
                params["continuation-token"] = token
            page = await self._list(params)
            for prefix in page.prefixes:
                match = pattern.match(prefix)
                if match is None:
                    raise APIError(
                        f"Unexpected prefix {prefix!r} in the versions of PMC{number}."
                    )
                versions.add(int(match.group(1)))
            token = page.next_continuation_token
            if token is None:
                return sorted(versions)

    async def objects(self, pmcid: str, version: int | None = None) -> list[ObjectInfo]:
        """Return every object of one article version, in key order.

        ``version`` picks a version; ``None`` takes the highest one, which
        costs one extra request.

        Raises:
            ConfigurationError: ``pmcid`` is not a PMCID.
            NotFoundError: ``version`` is ``None`` and the article has no
                version in the bucket.
        """
        number, resolved = await self._resolve_version(pmcid, version)
        objects: list[ObjectInfo] = []
        token: str | None = None
        while True:
            params: dict[str, str] = {
                "list-type": "2",
                "prefix": version_prefix(number, resolved),
            }
            if token is not None:
                params["continuation-token"] = token
            page = await self._list(params)
            objects.extend(page.objects)
            token = page.next_continuation_token
            if token is None:
                return objects

    async def manifest(self, pmcid: str, version: int | None = None) -> ArticleManifest:
        """Return the manifest of one article version.

        The manifest names the files of the version with their md5, and the
        licence and the flags that say what may be redistributed.
        ``version`` picks a version; ``None`` takes the highest one, which
        costs one extra request.

        Raises:
            ConfigurationError: ``pmcid`` is not a PMCID.
            NotFoundError: The bucket holds no manifest for the version.
        """
        number, resolved = await self._resolve_version(pmcid, version)
        response = await self._client.request("GET", metadata_key(number, resolved))
        return validate_model(
            ArticleManifest,
            self._client._parse_body(response),
            request=attached_request(response),
            response=response,
        )

    async def download(self, source: str | ObjectInfo, dest: Path | str) -> Path:
        """Stream one object to ``dest`` and return the path.

        ``source`` is a URL of a manifest (``s3://pmc-oa-opendata/<key>?md5=``),
        the same object as an HTTPS URL of this bucket, an object key, or an
        :class:`~bibliofabric.pmc.ObjectInfo`. An interrupted download leaves
        no partial file. When the source declares an md5, the file is checked
        against it after the download; a file that does not match is removed
        and raises.

        Raises:
            APIError: The downloaded file does not match the declared md5.
            ConfigurationError: ``source`` names no key of this bucket.
        """
        if isinstance(source, ObjectInfo):
            key, md5 = source.key, source.md5
        else:
            key, md5 = self._split_source(source)
        path = await self._client.download(key, dest)
        if md5 is None:
            return path
        with path.open("rb") as handle:
            digest = hashlib.file_digest(handle, "md5").hexdigest()
        if digest != md5:
            path.unlink(missing_ok=True)
            raise APIError(
                f"Downloaded {key!r} does not match the md5 its source declares "
                f"({md5}); the file has {digest}. It was removed."
            )
        return path

    def _split_source(self, source: str) -> tuple[str, str | None]:
        """Return the key and the md5 of a URL or a key, as this bucket serves them."""
        text = source.strip()
        base = f"{self._client.base_url}/"
        if text.startswith(("http://", "https://")):
            if not text.startswith(base):
                raise ConfigurationError(
                    f"{source!r} is not an object of the bucket at "
                    f"{self._client.base_url}."
                )
            text = text[len(base) :]
        return split_object_source(text)

    async def _resolve_version(
        self, pmcid: str, version: int | None
    ) -> tuple[str, int]:
        """Return the PMCID number and the version to read."""
        number = pmcid_number(pmcid)
        if version is not None:
            return number, version
        versions = await self.versions(pmcid)
        if not versions:
            raise NotFoundError(
                f"PMC{number} has no article version in the Open Data bucket."
            )
        return number, max(versions)

    async def _list(self, params: dict[str, str]) -> ListObjectsPage:
        """Send one ListObjectsV2 request and parse its page."""
        response = await self._client.request("GET", "", params=params)
        return parse_list_objects(decode_xml(response))


__all__ = ["OpenDataResource"]
