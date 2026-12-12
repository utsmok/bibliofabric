"""Resource base shared by the iCite resources.

iCite differs from the bibliofabric defaults in three ways: the API has no
paging, sorting, selection, or query language, PubMed ids travel in one
comma-joined ``pmids`` parameter, and the gateway answers ``HEAD`` with the
same 200 as an existing record, so ``exists()`` reads ``GET`` instead.
"""

from collections.abc import Sequence
from typing import Any, override

from pydantic import BaseModel

from bibliofabric import Resource
from bibliofabric.exceptions import ConfigurationError, NotFoundError
from bibliofabric.ids import normalize_pmid

from ..dialect import ICITE_DIALECT


class ICiteResource[E: BaseModel](Resource[E]):
    """Base client for iCite resources: PubMed id normalization."""

    dialect = ICITE_DIALECT

    @override
    def _normalize_id(self, value: str) -> str:
        """Return the bare PubMed id.

        ``https://pubmed.ncbi.nlm.nih.gov/22897185/`` and ``22897185`` both
        become ``22897185``. A value that is not a bare PubMed id raises
        :class:`ConfigurationError`, because iCite silently ignores values
        it cannot parse and then answers its first 1000 records.
        """
        bare = normalize_pmid(value.strip())
        if not bare.isdigit():
            raise ConfigurationError(
                f"iCite accepts bare PubMed ids only, got {value!r}."
            )
        return bare

    @override
    def _build_batch_params(self, field: str, values: Sequence[str]) -> dict[str, Any]:
        """Join one batch chunk into iCite's single ``pmids`` parameter."""
        if field != "pmid":
            raise ConfigurationError(
                f"{type(self).__name__} batches by 'pmid' only, got {field!r}."
            )
        return {"pmids": ",".join(values)}

    @override
    async def exists(self, id: str | int) -> bool:
        """Return ``True`` when the PubMed id is in iCite.

        The single-record route answers 200 with ``{"data": []}`` for an
        unknown id, so the probe reads ``GET`` and the record list, not the
        status code.
        """
        try:
            await self.get(id)
        except NotFoundError:
            return False
        return True


__all__ = ["ICiteResource"]
