"""Client for the ``Special:EntityData`` routes.

``Special:EntityData/{id}.{format}`` serves the full entity per format
without authentication and without the 50-id limit of ``wbgetentities``.
Verified formats on 2026-11-27: ``json``, ``jsonld``, ``rdf``, ``nt``,
``ttl``, ``n3``; ``nquads``, ``trig``, and ``svg`` answer 415. The ``json``
payload is the same shape as ``wbgetentities``. The ``revision`` parameter
serves an old revision; an unknown revision answers 404 with an HTML page,
an invalid id 400 with ``Invalid ID: ...``.
"""

from typing import Any

from bibliofabric import BaseApiClient, attached_request, validate_model
from bibliofabric.exceptions import ConfigurationError

from ..ids import normalize_wikidata_id
from ..models import Entity, EntityDataDocument, EntityDataResult

JSON_FORMAT = "json"
JSONLD_FORMAT = "jsonld"
TEXT_FORMATS = frozenset({"jsonld", "rdf", "nt", "ttl", "n3"})
ALL_FORMATS = frozenset({JSON_FORMAT, *TEXT_FORMATS})

ENTITY_PATH = "wiki/Special:EntityData"
ENTITY_RESOLVER_PATH = "entity"


def _redirected_entity(body: Any, requested: str) -> dict[str, Any] | None:
    """Return the record of ``requested``, resolved through ``redirects``.

    The payload is a ``wbgetentities`` envelope whose ``entities`` member is
    keyed by the redirect target, so the requested id maps through the
    ``redirects`` member first.
    """
    entities = body.get("entities") if isinstance(body, dict) else None
    if not isinstance(entities, dict):
        return None
    redirects = body.get("redirects") if isinstance(body, dict) else None
    key = requested
    if isinstance(redirects, list):
        for entry in redirects:
            if (
                isinstance(entry, dict)
                and entry.get("from") == requested
                and isinstance(entry.get("to"), str)
            ):
                key = entry["to"]
                break
    record = entities.get(key)
    return record if isinstance(record, dict) else None


class EntityDataResource:
    """Client for ``Special:EntityData`` and the ``/entity/{id}`` resolver."""

    def __init__(self, client: BaseApiClient) -> None:
        """Build the resource client on a ``WikidataClient``."""
        self._client = client

    async def get(
        self,
        id: str,
        *,
        output_format: str = JSON_FORMAT,
        revision: int | None = None,
    ) -> EntityDataResult:
        """Fetch the full entity in one serialization.

        Args:
            id: Entity id (``Q42``, ``P31``, ``L2``) or a URL form. A
                redirect id answers with the entity of its target.
            output_format: One of ``json``, ``jsonld``, ``rdf``, ``nt``,
                ``ttl``, ``n3``; anything else is rejected client-side
                because the service answers 415 for the remaining suffixes.
            revision: Serve this revision id instead of the current one.

        Returns:
            An :class:`~bibliofabric.wikidata.EntityDataResult` whose ``entity``
            carries the parsed :class:`~bibliofabric.wikidata.Entity` for
            ``output_format="json"``, and whose ``document`` carries the raw text
            and content type for the RDF formats.
        """
        if output_format not in ALL_FORMATS:
            raise ConfigurationError(
                f"output_format must be one of {sorted(ALL_FORMATS)}, got {output_format!r}."
            )
        normalized = normalize_wikidata_id(id)
        request_params = {"revision": str(revision)} if revision is not None else None
        response = await self._client.request(
            "GET",
            f"{ENTITY_PATH}/{normalized}.{output_format}",
            params=request_params,
        )
        content_type = response.headers.get("content-type", "").split(";")[0].strip()
        if output_format == JSON_FORMAT:
            body = self._client._parse_body(response)
            record = _redirected_entity(body, normalized)
            entity = (
                validate_model(
                    Entity,
                    record,
                    request=attached_request(response),
                    response=response,
                )
                if isinstance(record, dict)
                else None
            )
            return EntityDataResult(
                id=normalized,
                format=output_format,
                content_type=content_type,
                entity=entity,
            )
        document = EntityDataDocument(
            id=normalized,
            format=output_format,
            content_type=content_type,
            text=response.text,
        )
        return EntityDataResult(
            id=normalized,
            format=output_format,
            content_type=content_type,
            document=document,
        )

    async def negotiate(
        self,
        id: str,
        *,
        accept: str,
        revision: int | None = None,
    ) -> EntityDataDocument:
        """Fetch the entity through ``/entity/{id}`` content negotiation.

        ``/entity/{id}`` on the main host answers 303 to
        ``Special:EntityData/{id}.{format}`` based on the ``Accept`` header;
        this method follows the redirect.
        """
        normalized = normalize_wikidata_id(id)
        request_params = {"revision": str(revision)} if revision is not None else None
        response = await self._client.request(
            "GET",
            f"{ENTITY_RESOLVER_PATH}/{normalized}",
            headers={"Accept": accept},
            params=request_params,
            follow_redirects=True,
        )
        content_type = response.headers.get("content-type", "").split(";")[0].strip()
        return EntityDataDocument(
            id=normalized,
            format="negotiated",
            content_type=content_type,
            text=response.text,
        )


__all__ = ["EntityDataResource"]
