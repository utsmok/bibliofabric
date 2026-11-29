"""The ``{"value": ...}`` wrappers ORCID uses for text, numbers, and dates.

Almost every scalar in an ORCID document is wrapped as ``{"value": ...}``
with optional attributes such as ``transient``. Use the ``text`` property
 instead of walking dictionaries.
"""

from pydantic import BaseModel, ConfigDict


class TextValue(BaseModel):
    """A wrapped text value, for example ``{"value": "2020"}``."""

    value: str | None = None

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    @property
    def text(self) -> str | None:
        """The unwrapped text, or ``None``."""
        return self.value


class IntValue(BaseModel):
    """A wrapped integer value, used for epoch-millisecond timestamps."""

    value: int | None = None

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    @property
    def text(self) -> str | None:
        """The value as text, or ``None``."""
        return None if self.value is None else str(self.value)


__all__ = ["IntValue", "TextValue"]
