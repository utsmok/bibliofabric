"""Resource base shared by the RAiD resources.

The Federation API differs from the bibliofabric defaults in three ways:
record ids are RAiD handle paths that travel unquoted in the URL path
(``raid/10.26259/488751``), filters are individual query parameters of
which the API accepts at most one identifier filter per request, and the
search methods take ``updated_since`` and ``created_since`` sync windows
the shared dialect has no field for.
"""

from collections.abc import Mapping
from typing import Any, override
from urllib.parse import quote

from pydantic import BaseModel

from bibliofabric import Resource
from bibliofabric.exceptions import ConfigurationError
from bibliofabric.ids import is_raid, normalize_raid

from ..dialect import RAID_DIALECT
from ..filters import raid_filter_params

_TIME_OPTIONS = ("updated_since", "created_since")


class RaidResource[E: BaseModel](Resource[E]):
    """Base client for RAiD resources: id paths, filters, and sync windows."""

    dialect = RAID_DIALECT

    @override
    def _normalize_id(self, value: str) -> str:
        """Return the bare RAiD handle path (``10.26259/488751``)."""
        return normalize_raid(value)

    @override
    def _item_path(self, id: str | int) -> str:
        """Return the single-RAiD path, keeping the handle slash unquoted.

        The API routes ``/raid/{prefix}/{suffix}`` on the literal slash: a
        percent-encoded slash answers 404.
        """
        normalized = self._normalize_id(str(id)).strip("/")
        if not is_raid(normalized):
            raise ConfigurationError(
                f"{type(self).__name__} needs a RAiD handle (prefix/suffix, "
                f"optionally behind raid.org), got {id!r}."
            )
        prefix, _, suffix = normalized.partition("/")
        return (
            f"{self.path.rstrip('/')}/{quote(prefix, safe='')}/{quote(suffix, safe='')}"
        )

    @override
    def _build_filter_params(
        self, filters: BaseModel | Mapping[str, Any] | None
    ) -> dict[str, str]:
        """Serialize filters into query parameters.

        Each filter field is one query parameter. The API rejects a request
        that carries more than one identifier filter parameter with 400,
        so :func:`bibliofabric.raid.filters.raid_filter_params` raises
        :class:`ConfigurationError` for that combination before a request
        is sent.
        """
        return raid_filter_params(filters)

    @staticmethod
    def _time_options(
        params: Mapping[str, Any] | None,
        *,
        updated_since: str | None,
        created_since: str | None,
    ) -> dict[str, Any]:
        """Merge the ``updatedSince`` and ``createdSince`` sync windows into ``params``.

        Values take the forms the API accepts: epoch seconds, an ISO 8601
        date (midnight UTC), or a date-time with a time zone.
        """
        merged: dict[str, Any] = dict(params) if params else {}
        if updated_since is not None:
            merged["updatedSince"] = updated_since
        if created_since is not None:
            merged["createdSince"] = created_since
        return merged


__all__ = ["RaidResource"]
