"""Pydantic models for Zenodo deposition (deposit API) objects."""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ZenodoDepositionFile(BaseModel):
    """One file attached to a draft or published deposition."""

    model_config = ConfigDict(extra="allow")

    id: str | None = None
    filename: str | None = None
    key: str | None = None
    filesize: int | None = None
    size: int | None = None
    checksum: str | None = None
    links: dict[str, Any] = Field(default_factory=dict)


class ZenodoDeposition(BaseModel):
    """A Zenodo deposition returned by ``/api/deposit/depositions``."""

    model_config = ConfigDict(extra="allow")

    id: int | None = None
    record_id: int | None = None
    conceptrecid: str | None = None
    conceptdoi: str | None = None
    doi: str | None = None
    doi_url: str | None = None
    title: str | None = None
    state: str | None = None
    submitted: bool | None = None
    created: str | None = None
    modified: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    files: list[ZenodoDepositionFile] = Field(default_factory=list)
    links: dict[str, Any] = Field(default_factory=dict)


__all__ = ["ZenodoDeposition", "ZenodoDepositionFile"]
