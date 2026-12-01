"""Client for the vault (batch download) routes of the archive API."""

from pathlib import Path

from bibliofabric import unsupported_operation
from bibliofabric.exceptions import ConfigurationError

from ..dialect import VAULT_BUNDLES
from ..ids import swhid_path
from ..models import VaultTask
from .resources import SoftwareHeritageResource


class VaultResource(SoftwareHeritageResource[VaultTask]):
    """Client for the ``/vault/`` routes.

    The routes report the cooking status of a bundle (``flat``, ``git-bare``,
    or ``gitfast``) for a SWHID and serve the cooked archive. Cooking itself
    is a POST write and out of scope: a status call answers ``404`` until
    someone requested the cooking, upstream or through the web application.
    """

    path = "vault"
    model = VaultTask
    batch_size = 0

    @staticmethod
    def _bundle_path(bundle: str, swhid: str, *, raw: bool) -> str:
        """Return the vault route path for one bundle type."""
        if bundle not in VAULT_BUNDLES:
            raise ConfigurationError(
                f"Unknown bundle {bundle!r}; use one of "
                f"{', '.join(sorted(VAULT_BUNDLES))}."
            )
        suffix = "/raw/" if raw else "/"
        return f"vault/{bundle}/{swhid_path(swhid)}{suffix}"

    async def status(self, bundle: str, swhid: str) -> VaultTask:
        """Return the cooking status of one bundle for a SWHID."""
        return await self._get_one(
            self._bundle_path(bundle, swhid, raw=False), VaultTask
        )

    async def download(self, bundle: str, swhid: str, dest: Path | str) -> Path:
        """Download the cooked bundle to ``dest``.

        The route answers ``404`` while the bundle has not been cooked or is
        still cooking.
        """
        return await self._client.download(
            self._bundle_path(bundle, swhid, raw=True),
            dest,
            headers={"Accept": "*/*"},
        )

    get = unsupported_operation("get", use="status() for the cooking status")
    search = unsupported_operation("search")
    iterate = unsupported_operation("iterate")
    collect = unsupported_operation("collect")
    count = unsupported_operation("count")
    batch_get = unsupported_operation("batch_get")


__all__ = ["VaultResource"]
