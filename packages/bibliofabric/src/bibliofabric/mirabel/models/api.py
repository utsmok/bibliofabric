"""Envelope models that are not records: the redirection body."""

from pydantic import BaseModel, ConfigDict, Field

from bibliofabric import SafeStr


class Redirection(BaseModel):
    """The JSON body of a ``/titres/{id}``, ``/revues/{id}``, or
    ``/editeurs/{id}`` answer whose id was merged into another.

    ``nouvel_id`` is the id of the surviving record. The resource clients
    follow the redirection transparently and return the record under the
    new id.
    """

    code: int | None = None
    nouvel_id: int | None = Field(None, alias="nouvelid")
    url: SafeStr | None = None

    model_config = ConfigDict(extra="allow", populate_by_name=True)


__all__ = ["Redirection"]
