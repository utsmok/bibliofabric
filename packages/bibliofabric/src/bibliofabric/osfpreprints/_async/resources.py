"""Resource base shared by the OSF Preprints resources.

OSF addresses every single entity with a trailing slash and answers the
slash-less path with a 301 redirect, so the base keeps trailing slashes on
item paths. Filters travel as one bracketed query parameter per criterion
(the framework default dumps the alias as the key).
"""

from collections.abc import Mapping, Sequence
from typing import Any, ClassVar, override
from urllib.parse import quote

from pydantic import BaseModel

from bibliofabric import Resource
from bibliofabric.exceptions import ConfigurationError

from ..dialect import OSF_DIALECT


class OsfResourceBase[E: BaseModel](Resource[E]):
    """Base client for OSF resources: trailing-slash paths and sort guard."""

    dialect = OSF_DIALECT
    #: Sort values the route accepts; ``None`` skips the check for routes
    #: without a verified sort list. OSF silently ignores unknown sorts.
    _sort_options: ClassVar[frozenset[str] | None] = None

    @override
    def _item_path(self, id: str | int) -> str:
        """Return the single-entity path with the trailing slash OSF needs."""
        normalized = self._normalize_id(str(id))
        if not normalized:
            raise ConfigurationError(
                f"{type(self).__name__}._item_path requires a non-empty id."
            )
        return f"{self.path.rstrip('/')}/{quote(normalized, safe='')}/"

    @override
    def _search_params(
        self,
        *,
        filters: BaseModel | Mapping[str, Any] | None,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page: int | None = None,
        page_size: int | None = None,
        cursor: str | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> dict[str, str]:
        """Build the query parameters and reject unverifiable sorts."""
        if sort is not None and not isinstance(sort, str) and not sort:
            raise ConfigurationError("sort must not be empty.")
        wanted = sort if isinstance(sort, str) else ",".join(sort) if sort else None
        options = type(self)._sort_options
        if wanted is not None and options is not None and wanted not in options:
            raise ConfigurationError(
                f"sort must be one of {sorted(options)}, got {wanted!r}."
            )
        return super()._search_params(
            filters=filters,
            query=query,
            sort=sort,
            select=select,
            page=page,
            page_size=page_size,
            cursor=cursor,
            params=params,
        )


def _require_id(owner: str, id: str) -> str:
    """Return the stripped scoped id, raising on a blank one."""
    normalized = id.strip()
    if not normalized:
        raise ConfigurationError(f"{owner} requires a non-empty id.")
    return normalized


__all__ = ["OsfResourceBase"]
