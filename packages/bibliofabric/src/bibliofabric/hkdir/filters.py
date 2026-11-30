"""The DBH query filter language for the kanalregister API.

Every ``hentJSONTabellData`` / ``hentCSVTabellData`` request body must
carry at least one filter clause. A clause names one variable of the table
and a selection that reads ``filter`` plus ``values`` and an optional
``exclude`` list. The client wraps one or more clauses in a
:class:`DbhFilterSet` for :meth:`search`; with no filters the resource
sends a match-all clause on its default variable.
"""

from collections.abc import Sequence
from typing import Any, Literal

from pydantic import BaseModel, RootModel, model_serializer

#: Selection kinds the DBH query language accepts.
FilterKind = Literal["all", "item", "between", "like", "top", "greaterthan", "lessthan"]


class DbhFilter(BaseModel):
    """One filter clause of the DBH query language.

    ``values`` and ``exclude`` travel as strings on the wire, so years and
    ids pass as ``"2024"`` or ``"478900"``. ``exclude`` may stay empty; the
    API treats ``"item"`` clauses without ``exclude``.

    Examples: ``DbhFilter(variabel="Tidsskrift id", filter="item",
    values=["478900"])`` or ``DbhFilter(variabel="Sist endret",
    filter="between", values=["Jan 01 2026", "Jun 30 2026"])``.
    """

    variabel: str
    filter: FilterKind
    values: Sequence[str]
    exclude: Sequence[str] = ()

    @model_serializer
    def _to_body(self) -> dict[str, Any]:
        return {
            "variabel": self.variabel,
            "selection": {
                "filter": self.filter,
                "values": list(self.values),
                "exclude": list(self.exclude),
            },
        }


class DbhFilterSet(RootModel[Sequence[DbhFilter]]):
    """Several filter clauses sent as one query filter list."""

    def __iter__(self) -> Any:  # noqa: D105 - plain delegation
        return iter(self.root)

    def __len__(self) -> int:
        return len(self.root)


__all__ = ["DbhFilter", "DbhFilterSet", "FilterKind"]
