"""Pydantic models for Open Textbook Library subject records."""

from pydantic import BaseModel, ConfigDict

from bibliofabric import SafeInt, SafeList, SafeStr

_Config = ConfigDict(extra="allow")


class Subject(BaseModel):
    """One subject of the Open Textbook Library.

    The subject list route serves the twelve top-level subjects, each with
    its children nested in ``child_subjects``. ``child_subjects`` entries
    have the same shape, always without further children.
    """

    id: SafeInt | None = None
    name: SafeStr | None = None
    call_number: SafeStr | None = None
    textbooks_count: SafeInt | None = None
    child_subjects: SafeList["Subject"] = []
    url: SafeStr | None = None

    model_config = _Config


__all__ = ["Subject"]
