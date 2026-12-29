"""Pydantic model for a fatcat work record."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict

from bibliofabric import SafeStr


class Work(BaseModel):
    """A fatcat work: the group of releases that are versions of one paper.

    A work carries no bibliographic fields of its own; its releases do.
    """

    id: SafeStr | None = None
    created: datetime | None = None
    updated: datetime | None = None
    extra: dict[str, Any] | None = None
    source: SafeStr | None = None
    hidden_reason: SafeStr | None = None
    hidden_when: datetime | None = None

    model_config = ConfigDict(extra="allow")
