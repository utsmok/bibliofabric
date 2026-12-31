"""The routes of the bitstreams of a DSpace 7 installation.

A bitstream's ``content`` route answers a redirect to the installation's
file store, often another host. The core ``download()`` follows it and
streams the bytes to the destination file.
"""

import hashlib
from pathlib import Path
from urllib.parse import quote

from bibliofabric import BaseApiClient, attached_request, validate_model
from bibliofabric.exceptions import APIError, ConfigurationError

from ...models import DspaceFile


class BitstreamsResource:
    """The bitstreams: read one and download its content."""

    def __init__(self, client: BaseApiClient) -> None:
        self._client = client

    async def get(self, uuid: str) -> DspaceFile:
        """Return one bitstream by its UUID.

        The answer equals the entry the bundle listings carry: name, size,
        checksum, metadata, and the ``content`` link.

        Raises:
            ConfigurationError: ``uuid`` is empty or invalid.
            NotFoundError: The installation holds no bitstream with ``uuid``.
        """
        encoded = quote(_bitstream_uuid(uuid), safe="")
        response = await self._client.request("GET", f"core/bitstreams/{encoded}")
        return validate_model(
            DspaceFile,
            self._client._parse_body(response),
            request=attached_request(response),
            response=response,
        )

    async def download(
        self, source: str | DspaceFile, dest: Path | str, *, verify: bool = False
    ) -> Path:
        """Stream one bitstream to ``dest`` and return the path.

        ``source`` is a bitstream UUID or a :class:`DspaceFile`. The bytes
        come uncompressed from the file store, so the file on disk is the
        stored file byte for byte.

        ``verify=True`` hashes the file with the algorithm the bitstream
        declares and compares it with the declared checksum; a mismatch
        removes the file and raises. A UUID then costs one extra request
        for the bitstream's details. The check is off by default because the
        file store of MIT served a file whose md5 differed from the
        registered one on 2026-12-29.

        Raises:
            APIError: ``verify`` is set and the file does not match the
                declared checksum; the file has been removed.
            ConfigurationError: ``verify`` is set and the bitstream declares
                no checksum, or an algorithm Python's ``hashlib`` lacks.
            NotFoundError: The installation holds no bitstream ``source``.
        """
        if isinstance(source, DspaceFile):
            file: DspaceFile | None = source
            url = self._content_url(source)
        else:
            uuid = _bitstream_uuid(source)
            file = await self.get(uuid) if verify else None
            url = f"core/bitstreams/{quote(uuid, safe='')}/content"
        # identity: the file store gzips on the fly otherwise, and the stored
        # bytes are what the checksum comparison needs.
        path = await self._client.download(
            url, dest, headers={"Accept-Encoding": "identity"}
        )
        if verify and file is not None:
            self._check(path, file)
        return path

    def _content_url(self, file: DspaceFile) -> str:
        """Return the content route of ``file``: its link, else its UUID."""
        if file.content_url:
            return file.content_url
        encoded = quote(_bitstream_uuid(file.uuid), safe="")
        return f"core/bitstreams/{encoded}/content"

    def _check(self, path: Path, file: DspaceFile) -> None:
        """Compare the checksum of ``path`` with the one ``file`` declares."""
        checksum = file.checksum
        if checksum is None or not checksum.value or not checksum.algorithm:
            raise ConfigurationError(
                f"Bitstream {file.uuid} declares no checksum to verify against."
            )
        algorithm = checksum.algorithm.strip().lower().replace("-", "")
        try:
            with path.open("rb") as handle:
                digest = hashlib.file_digest(handle, algorithm).hexdigest()
        except ValueError as error:
            raise ConfigurationError(
                f"Bitstream {file.uuid} declares the checksum algorithm "
                f"{checksum.algorithm!r}, which hashlib does not know."
            ) from error
        if digest != checksum.value.strip().lower():
            path.unlink()
            raise APIError(
                f"Downloaded {file.name!r} does not match the declared "
                f"{checksum.algorithm} {checksum.value}; the file has {digest}. "
                "It was removed."
            )


def _bitstream_uuid(uuid: str | None) -> str:
    """Return a non-empty, stripped bitstream UUID or raise ConfigurationError."""
    if uuid is None:
        raise ConfigurationError("The bitstream carries no uuid.")
    stripped = uuid.strip()
    if not stripped:
        raise ConfigurationError("The bitstream uuid must be a non-empty string.")
    if stripped in {".", ".."}:
        raise ConfigurationError(f"Invalid bitstream uuid: {stripped!r}.")
    return stripped


__all__ = ["BitstreamsResource"]
