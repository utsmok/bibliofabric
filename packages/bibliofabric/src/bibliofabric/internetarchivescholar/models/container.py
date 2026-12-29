"""Pydantic model for a fatcat container record."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict

from bibliofabric import SafeStr


class Container(BaseModel):
    """A fatcat container: the journal or series a release appears in.
    ``container_type`` is ``journal`` for most records. ``extra`` carries
    the fields of the import source (``doaj``, ``ezb``, ``urls``,
    ``abbrev``, ``country``, ``languages``, ...). A placeholder container
    exists for the ISSN ``0000-0000`` (2026-12-29).
    """

    id: SafeStr | None = None
    created: datetime | None = None
    updated: datetime | None = None
    extra: dict[str, Any] | None = None
    source: SafeStr | None = None
    hidden_reason: SafeStr | None = None
    hidden_when: datetime | None = None
    name: SafeStr | None = None
    container_type: SafeStr | None = None
    publisher: SafeStr | None = None
    issnl: SafeStr | None = None
    issne: SafeStr | None = None
    issnp: SafeStr | None = None
    wikidata_qid: SafeStr | None = None

    model_config = ConfigDict(extra="allow")
