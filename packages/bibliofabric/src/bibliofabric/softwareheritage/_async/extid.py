"""Client for the external identifier routes of the archive API."""

from bibliofabric import unsupported_operation
from bibliofabric.exceptions import ConfigurationError

from ..dialect import EXTID_FORMATS
from ..ids import swhid_path
from ..models import Extid
from .resources import SoftwareHeritageResource


class ExtidResource(SoftwareHeritageResource[Extid]):
    """Client for the ``/extid/`` routes."""

    path = "extid"
    model = Extid
    batch_size = 0

    async def by_extid(
        self,
        extid_type: str,
        extid_format: str,
        extid: str,
        *,
        extid_version: int | None = None,
    ) -> Extid:
        """Fetch the archived object an external identifier targets.

        ``extid_format`` is ``base64url``, ``hex``, or ``raw``; the value
        travels encoded in the path as ``extid/{type}/{format}:{value}/``.
        ``extid_version`` is required by the Guix and Nix identifier types.
        """
        if extid_format not in EXTID_FORMATS:
            raise ConfigurationError(
                f"Unknown extid_format {extid_format!r}; use one of "
                f"{', '.join(sorted(EXTID_FORMATS))}."
            )
        params = {"extid_version": extid_version} if extid_version is not None else None
        return await self._get_one(
            f"extid/{extid_type}/{extid_format}:{extid}/", Extid, params=params
        )

    async def targets(
        self,
        swhid: str,
        *,
        extid_type: str | None = None,
        extid_format: str | None = None,
        extid_version: int | None = None,
    ) -> list[Extid]:
        """Return the external identifiers that target an archived object.

        ``extid_type`` and ``extid_version`` only travel together, as the
        route requires; ``extid_format`` defaults to ``hex`` upstream.
        """
        if (extid_type is None) != (extid_version is None):
            raise ConfigurationError(
                "extid_type and extid_version must be provided together."
            )
        if extid_format is not None and extid_format not in EXTID_FORMATS:
            raise ConfigurationError(
                f"Unknown extid_format {extid_format!r}; use one of "
                f"{', '.join(sorted(EXTID_FORMATS))}."
            )
        params = {
            key: value
            for key, value in {
                "extid_type": extid_type,
                "extid_format": extid_format,
                "extid_version": extid_version,
            }.items()
            if value is not None
        }
        return await self._get_list(
            f"extid/target/{swhid_path(swhid)}/", Extid, params=params or None
        )

    get = unsupported_operation("get", use="by_extid() for one external identifier")
    search = unsupported_operation("search")
    iterate = unsupported_operation("iterate")
    collect = unsupported_operation("collect")
    count = unsupported_operation("count")
    batch_get = unsupported_operation("batch_get", use="get() per external identifier")


__all__ = ["ExtidResource"]
