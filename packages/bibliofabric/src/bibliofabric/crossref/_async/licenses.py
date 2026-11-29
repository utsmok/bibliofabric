"""Licenses resource: the ``/licenses`` list route.

Crossref has no single-license route (verified live: ``/licenses/{id}``
returns 404); only the list endpoint exists.
"""

from collections.abc import Mapping, Sequence
from typing import Any

from bibliofabric import OnError
from bibliofabric.exceptions import ConfigurationError, ValidationError

from ..models import License
from .dialect import CrossrefResource


class LicensesResource(CrossrefResource[License]):
    """Typed client for the Crossref ``/licenses`` route (list/iterate only)."""

    path = "licenses"
    model = License

    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> License:
        """Not supported: Crossref has no ``/licenses/{id}`` route."""
        raise ConfigurationError(
            "Crossref has no /licenses/{id} route; use search() or iterate()."
        )

    async def batch_get(
        self,
        ids: Sequence[str],
        *,
        field: str = "id",
        select: Sequence[str] | None = None,
        batch_size: int | None = None,
        concurrency: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> dict[str, License]:
        """Not supported: the ``/licenses`` route accepts no id filter."""
        raise ConfigurationError(
            f"{type(self).__name__}.batch_get is disabled: the /licenses "
            "route accepts no id filter. Use search() or iterate()."
        )

    async def exists(self, id: str | int) -> bool:
        """Not supported: Crossref has no ``/licenses/{id}`` route."""
        raise ConfigurationError(
            "Crossref has no /licenses/{id} route; use search() or iterate()."
        )
