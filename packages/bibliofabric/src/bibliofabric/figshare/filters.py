"""Pydantic filter models for the Figshare search bodies.

The keys match the POST search bodies of ``/articles/search``,
``/collections/search``, and ``/projects/search`` one for one; the plain
list routes accept the same keys as query parameters. Dates are ISO 8601
(``YYYY-MM-DD`` or ``YYYY-MM-DDTHH:mm:ssZ``).
"""

from pydantic import BaseModel, ConfigDict


class _FigshareFilters(BaseModel):
    """Shared config: unknown keys preserved, snake_case names as sent."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)


class ArticlesFilter(_FigshareFilters):
    """Filter model for the article routes (list and search)."""

    institution: int | None = None
    published_since: str | None = None
    modified_since: str | None = None
    group: int | None = None
    resource_doi: str | None = None
    item_type: int | None = None
    doi: str | None = None
    handle: str | None = None
    project_id: int | None = None


class CollectionsFilter(_FigshareFilters):
    """Filter model for the collection routes (list and search)."""

    institution: int | None = None
    published_since: str | None = None
    modified_since: str | None = None
    group: int | None = None
    resource_doi: str | None = None
    doi: str | None = None
    handle: str | None = None


class ProjectsFilter(_FigshareFilters):
    """Filter model for the project routes (list and search)."""

    institution: int | None = None
    published_since: str | None = None
    modified_since: str | None = None
    group: int | None = None


__all__ = [
    "ArticlesFilter",
    "CollectionsFilter",
    "ProjectsFilter",
]
