"""Resource base and shared identifier handling of the lobid-gnd client."""

from collections.abc import Mapping
from typing import Any, override

from pydantic import BaseModel

from bibliofabric import Resource
from bibliofabric.filters import serialize_filter_params

from ..dialect import LOBIDGND_DIALECT
from ..filters import GndFilter

#: URL forms that point at a GND record, matched by their path tail.
_GND_URL_HOSTS = (
    "d-nb.info/gnd/",
    "lobid.org/gnd/",
)


class LobidGndResource[E: BaseModel](Resource[E]):
    """Base client for lobid-gnd resources.

    Normalizes GND identifiers (bare id, ``d-nb.info`` URL, ``lobid.org``
    URL, trailing ``.json``) and turns :class:`~bibliofabric.lobidgnd.GndFilter`
    models into the ``filter=type:<value>`` parameter.
    """

    @override
    def _normalize_id(self, value: str) -> str:
        text = value.strip()
        for host in _GND_URL_HOSTS:
            if host in text:
                text = text.rsplit(host, 1)[1]
        if text.endswith(".json"):
            text = text.removesuffix(".json")
        return text.strip("/")

    @override
    def _build_filter_params(
        self, filters: BaseModel | Mapping[str, Any] | None
    ) -> dict[str, str]:
        if filters is None:
            return {}
        if isinstance(filters, GndFilter):
            return {"filter": f"type:{filters.entity_type.strip()}"}
        return serialize_filter_params(filters)


__all__ = ["LOBIDGND_DIALECT", "LobidGndResource"]
