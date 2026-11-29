"""The answer of the ``/ra/`` registration agency lookup."""

from pydantic import BaseModel, ConfigDict, Field


class AgencyAnswer(BaseModel):
    """One entry of the ``GET /ra/{doi}`` JSON list.

    A known DOI carries the registration agency name in :attr:`agency`
    (the wire name is ``RA``; for example ``Crossref``, ``DataCite``,
    ``mEDRA``). An unknown or malformed DOI has ``agency=None`` and a
    ``status`` string (``DOI does not exist``, ``Invalid DOI``, or
    ``Unknown``). The HTTP status is 200 in every case.
    """

    doi: str = Field(alias="DOI")
    agency: str | None = Field(default=None, alias="RA")
    status: str | None = None

    model_config = ConfigDict(extra="allow", populate_by_name=True)


__all__ = ["AgencyAnswer"]
