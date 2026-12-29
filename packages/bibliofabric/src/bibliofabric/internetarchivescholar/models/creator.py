"""Pydantic model for a fatcat creator record."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict

from bibliofabric import SafeStr


class Creator(BaseModel):
    """A fatcat creator: a person, linked from a release through a contributor."""

    id: SafeStr | None = None
    created: datetime | None = None
    updated: datetime | None = None
    extra: dict[str, Any] | None = None
    source: SafeStr | None = None
    hidden_reason: SafeStr | None = None
    hidden_when: datetime | None = None
    display_name: SafeStr | None = None
    given_name: SafeStr | None = None
    surname: SafeStr | None = None
    orcid: SafeStr | None = None

    model_config = ConfigDict(extra="allow")
