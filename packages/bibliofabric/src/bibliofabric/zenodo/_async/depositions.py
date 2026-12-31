"""Client for the Zenodo deposit API (``/deposit/depositions``)."""

from collections.abc import Mapping
from pathlib import Path
from typing import Any
from urllib.parse import quote

from bibliofabric import BaseApiClient, attached_request, validate_model
from bibliofabric.exceptions import APIError, ConfigurationError

from ..ids import normalize_record_id
from ..models.deposition import ZenodoDeposition, ZenodoDepositionFile

_DEPOSITIONS_PATH = "deposit/depositions"


class DepositionsResource:
    """Client for creating, uploading, versioning, and publishing Zenodo depositions.

    Every route requires authentication (``api_token`` or OAuth2
    ``client_credentials`` with ``deposit:write deposit:actions`` scopes).
    """

    def __init__(self, client: BaseApiClient) -> None:
        """Bind the resource to an owning :class:`ZenodoClient`."""
        self._client = client

    def _deposition_path(self, deposition_id: str | int) -> str:
        return f"{_DEPOSITIONS_PATH}/{normalize_record_id(str(deposition_id))}"

    def _parse_deposition(self, response: Any) -> ZenodoDeposition:
        body = self._client._parse_body(response)
        if not isinstance(body, dict):
            raise APIError(
                f"The deposition route answered {type(body).__name__} instead "
                "of a JSON object.",
                request=attached_request(response),
                response=response,
            )
        return validate_model(
            ZenodoDeposition,
            body,
            request=attached_request(response),
            response=response,
        )

    async def list(
        self,
        *,
        status: str | None = None,
        q: str | None = None,
        page: int | None = None,
        page_size: int | None = None,
        all_versions: bool = False,
        params: Mapping[str, Any] | None = None,
    ) -> list[ZenodoDeposition]:
        """List depositions belonging to the authenticated account."""
        query: dict[str, Any] = dict(params or {})
        if status is not None:
            query["status"] = status
        if q is not None:
            query["q"] = q
        if page is not None:
            query["page"] = page
        if page_size is not None:
            query["size"] = page_size
        if all_versions:
            query["all_versions"] = 1
        response = await self._client.request(
            "GET", _DEPOSITIONS_PATH, params=query or None
        )
        body = self._client._parse_body(response)
        if not isinstance(body, list):
            raise APIError(
                f"The depositions list route answered {type(body).__name__} "
                "instead of a JSON array.",
                request=attached_request(response),
                response=response,
            )
        request = attached_request(response)
        return [
            validate_model(ZenodoDeposition, item, request=request, response=response)
            for item in body
        ]

    async def get(self, deposition_id: str | int) -> ZenodoDeposition:
        """Fetch one deposition by id."""
        response = await self._client.request(
            "GET", self._deposition_path(deposition_id)
        )
        return self._parse_deposition(response)

    async def create(
        self, metadata: Mapping[str, Any] | None = None
    ) -> ZenodoDeposition:
        """Create a new draft deposition, optionally with initial metadata."""
        payload: dict[str, Any] = {}
        if metadata is not None:
            payload["metadata"] = dict(metadata)
        response = await self._client.request("POST", _DEPOSITIONS_PATH, json=payload)
        return self._parse_deposition(response)

    async def update(
        self, deposition_id: str | int, metadata: Mapping[str, Any]
    ) -> ZenodoDeposition:
        """Replace the metadata block on a draft deposition."""
        response = await self._client.request(
            "PUT",
            self._deposition_path(deposition_id),
            json={"metadata": dict(metadata)},
        )
        return self._parse_deposition(response)

    async def delete(self, deposition_id: str | int) -> None:
        """Delete an unpublished draft deposition."""
        await self._client.request("DELETE", self._deposition_path(deposition_id))

    async def delete_file(self, deposition_id: str | int, file_id: str) -> None:
        """Delete one file from a draft deposition.

        A new version draft starts with the previous version's files; delete
        the ones the new version drops before publishing it.
        """
        await self._client.request(
            "DELETE",
            f"{self._deposition_path(deposition_id)}/files/{quote(file_id, safe='')}",
        )

    async def upload_file(
        self,
        deposition_id: str | int,
        file: Path | str | bytes,
        *,
        filename: str | None = None,
        bucket_url: str | None = None,
    ) -> ZenodoDepositionFile:
        """Upload a file into a draft deposition's bucket.

        Uses Zenodo's bucket PUT endpoint (supports large files up to 50 GB).
        ``file`` can be a filesystem path or raw ``bytes`` (in which case
        ``filename`` is required).
        """
        if isinstance(file, bytes):
            if not filename:
                raise ConfigurationError(
                    "filename is required when uploading raw bytes."
                )
            content: bytes | Path = file
            target_name = filename.strip()
        else:
            path = Path(file)
            target_name = (filename or path.name).strip()
            content = path
        if not target_name or "/" in target_name or "\\" in target_name:
            raise ConfigurationError(
                f"filename must be a plain file name, got {target_name!r}."
            )
        bucket = (bucket_url or "").strip()
        if not bucket:
            deposition = await self.get(deposition_id)
            raw_bucket = deposition.links.get("bucket")
            bucket = raw_bucket.strip() if isinstance(raw_bucket, str) else ""
        if not bucket:
            raise APIError(
                f"Deposition {deposition_id} did not provide a bucket link for upload."
            )
        url = f"{bucket.rstrip('/')}/{quote(target_name, safe='')}"
        response = await self._client.request(
            "PUT",
            url,
            content=content,
            headers={"Content-Type": "application/octet-stream"},
        )
        body = self._client._parse_body(response)
        if not isinstance(body, dict):
            raise APIError(
                f"The bucket upload route answered {type(body).__name__} instead "
                "of a JSON object.",
                request=attached_request(response),
                response=response,
            )
        return validate_model(
            ZenodoDepositionFile,
            body,
            request=attached_request(response),
            response=response,
        )

    async def new_version(
        self, deposition_id: str | int, *, follow_latest_draft: bool = True
    ) -> ZenodoDeposition:
        """Create a new version draft from a published deposition.

        By default fetches and returns the newly created draft deposition at
        ``links['latest_draft']`` so callers immediately receive the draft's
        ``id`` and ``links['bucket']``.
        """
        response = await self._client.request(
            "POST", f"{self._deposition_path(deposition_id)}/actions/newversion"
        )
        parent = self._parse_deposition(response)
        if not follow_latest_draft:
            return parent
        latest_draft = parent.links.get("latest_draft")
        if not isinstance(latest_draft, str) or not latest_draft.strip():
            raise APIError(
                f"newversion for deposition {deposition_id} did not return a "
                "links.latest_draft URL.",
                request=attached_request(response),
                response=response,
            )
        draft_response = await self._client.request("GET", latest_draft.strip())
        return self._parse_deposition(draft_response)

    async def edit(self, deposition_id: str | int) -> ZenodoDeposition:
        """Unlock a published deposition for metadata editing."""
        response = await self._client.request(
            "POST", f"{self._deposition_path(deposition_id)}/actions/edit"
        )
        return self._parse_deposition(response)

    async def discard(self, deposition_id: str | int) -> ZenodoDeposition:
        """Discard changes in the current editing session of a deposition."""
        response = await self._client.request(
            "POST", f"{self._deposition_path(deposition_id)}/actions/discard"
        )
        return self._parse_deposition(response)

    async def publish(self, deposition_id: str | int) -> ZenodoDeposition:
        """Publish a draft deposition (irreversible; mints a DOI)."""
        response = await self._client.request(
            "POST", f"{self._deposition_path(deposition_id)}/actions/publish"
        )
        return self._parse_deposition(response)


__all__ = ["DepositionsResource"]
