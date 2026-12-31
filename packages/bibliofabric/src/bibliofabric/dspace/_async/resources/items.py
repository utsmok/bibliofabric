"""The routes of the items of a DSpace 7 installation.

The REST API finds an item behind its handle through ``pid/find``, which
answers a redirect to the item. The item's ``bundles`` listing names the
bundles (``ORIGINAL`` holds the deposited files), and each bundle's
``bitstreams`` listing names its files. Both listings page through HAL
links: a page that is not the last one carries a ``next`` link.
"""

from typing import Any
from urllib.parse import quote

import httpx
from pydantic import BaseModel

from bibliofabric import BaseApiClient, attached_request, validate_model
from bibliofabric.exceptions import APIError, ConfigurationError

from ...ids import pid_identifier
from ...models import DspaceBundle, DspaceFile, DspaceItem, _HalPage


class ItemsResource:
    """The items: find one by handle or DOI, list its bundles and files."""

    def __init__(self, client: BaseApiClient) -> None:
        self._client = client

    async def find(self, value: str) -> DspaceItem:
        """Return the item behind a handle or a DOI.

        ``value`` is a handle in any spelling :func:`bibliofabric.dspace.split_handle`
        reads (``1721.1/12345``, ``hdl:1721.1/12345``, an ``hdl.handle.net``
        or ``/handle/`` URL, a Harvard DASH purl) or a DOI. The ``pid/find``
        route answers HTTP 302 with the item's URL in ``Location``; this
        method follows it. Only installations that register their DOIs as
        persistent identifiers answer the DOI form.

        Raises:
            ConfigurationError: ``value`` is neither a handle nor a DOI.
            NotFoundError: The installation holds no item behind ``value``.
        """
        response = await self._client.request(
            "GET",
            "pid/find",
            params={"id": pid_identifier(value)},
            follow_redirects=False,
        )
        if response.is_redirect and "location" in response.headers:
            response = await self._client.request("GET", response.headers["location"])
        return self._validate(DspaceItem, self._body(response), response)

    async def get(self, uuid: str) -> DspaceItem:
        """Return one item by its UUID.

        Raises:
            ConfigurationError: ``uuid`` is empty or invalid.
            NotFoundError: The installation holds no item with ``uuid``.
        """
        encoded = quote(_item_uuid(uuid), safe="")
        response = await self._client.request("GET", f"core/items/{encoded}")
        return self._validate(DspaceItem, self._body(response), response)

    async def bundles(self, item: str | DspaceItem) -> list[DspaceBundle]:
        """Return every bundle of the item, over every page.

        ``item`` is an item UUID or a :class:`DspaceItem`.

        Raises:
            ConfigurationError: ``item`` carries an empty or invalid UUID.
            NotFoundError: The installation holds no such item.
        """
        uuid = _item_uuid(item)
        return await self._walk(
            f"core/items/{quote(uuid, safe='')}/bundles", "bundles", DspaceBundle
        )

    async def files(
        self, item: str | DspaceItem, *, bundle: str = "ORIGINAL"
    ) -> list[DspaceFile]:
        """Return every bitstream of the bundle ``bundle`` of the item.

        ``item`` is an item UUID or a :class:`DspaceItem`. Each bitstream
        carries its name, size, checksum, and ``content_url``. The default
        bundle is ``ORIGINAL``, the deposited files; an item that has no
        bundle of that name returns an empty list.

        Raises:
            NotFoundError: The installation holds no such item.
        """
        uuid = _item_uuid(item)
        target = next(
            (entry for entry in await self.bundles(uuid) if entry.name == bundle),
            None,
        )
        if target is None:
            return []
        url = target.bitstreams_url
        if url is None:
            raise APIError(
                f"The bundle {bundle!r} of item {uuid} carries no bitstreams link."
            )
        return await self._walk(url, "bitstreams", DspaceFile)

    async def _walk[M: BaseModel](
        self, url: str | None, key: str, model: type[M]
    ) -> list[M]:
        """Return the records under ``key`` of a listing, following ``next``."""
        records: list[M] = []
        while url is not None:
            response = await self._client.request("GET", url)
            page = self._validate(_HalPage, self._body(response), response)
            embedded: list[dict[str, Any]] = page.embedded.get(key, [])
            records.extend(
                self._validate(model, record, response) for record in embedded
            )
            url = page.next_href
        return records

    def _body(self, response: httpx.Response) -> Any:
        """Return the parsed JSON body of ``response``."""
        return self._client._parse_body(response)

    def _validate[M: BaseModel](
        self, model: type[M], data: Any, response: httpx.Response
    ) -> M:
        """Validate ``data`` against ``model`` with the request attached."""
        return validate_model(
            model, data, request=attached_request(response), response=response
        )


def _item_uuid(item: str | DspaceItem) -> str:
    """Return the stripped UUID of ``item``, rejecting empty or dot-segment values."""
    if isinstance(item, DspaceItem):
        if item.uuid is None or not item.uuid.strip():
            raise ConfigurationError("The item carries no uuid.")
        stripped = item.uuid.strip()
    else:
        stripped = item.strip()
        if not stripped:
            raise ConfigurationError("The item uuid must be a non-empty string.")
    if stripped in {".", ".."}:
        raise ConfigurationError(f"Invalid item uuid: {stripped!r}.")
    return stripped


__all__ = ["ItemsResource"]
