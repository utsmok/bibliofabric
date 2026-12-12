"""Pydantic models for Wanfang records."""

from .work import (
    ResourceType,
    WanfangFilter,
    WanfangFilters,
    WanfangWork,
    field_value,
    work_url,
)

__all__ = [
    "ResourceType",
    "WanfangFilter",
    "WanfangFilters",
    "WanfangWork",
    "field_value",
    "work_url",
]
