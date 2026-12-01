"""Pydantic filter models for the Open Policy Finder API.

The API reads filters from one ``filter`` query parameter whose value is a
JSON array of up to three ``[field, operator, value]`` arrays, combined as
AND. Four operators exist: ``equals`` (whole value), ``contains word``
(word match in a text field), and ``gte``/``lte`` for numbers and dates.

Each filter model field maps to one criterion. The field name is the wire
field name, and the last suffix selects the operator: none for ``equals``,
``_word`` for ``contains word``, ``_gte`` and ``_lte`` for ``gte`` and
``lte``. Dates accept a year (``2020``), a month (``2020-07``), a day
(``2020-07-05``), or an ISO 8601 timestamp with ``Z``. Values travel as
JSON strings, matching the published examples.

The developer documentation lists filter fields for funder, publisher,
publisher_policy, publication, and repository. It lists none for
funder_group, so ``FunderGroupFilters`` does not exist and
``client.funder_groups.search()`` takes only the paging arguments.
"""

import json
from collections.abc import Mapping
from datetime import UTC, date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

_SharedConfig = ConfigDict(extra="allow", populate_by_name=True)

#: Criterion suffixes the base resource strips into operators, longest first.
SUFFIX_OPERATORS: tuple[tuple[str, str], ...] = (
    ("_gte", "gte"),
    ("_lte", "lte"),
    ("_word", "contains word"),
)

DateFilterValue = str | date | datetime | None
IntFilterValue = int | None


def _criterion_value(value: Any) -> str:
    """Render one criterion value the way the published examples do."""
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, datetime):
        if value.tzinfo is not None:
            value = value.astimezone(UTC)
        return value.strftime("%Y-%m-%dT%H:%M:%SZ")
    if isinstance(value, date):
        return value.isoformat()
    return str(value)


def filter_param(
    filters: BaseModel | Mapping[str, Any] | None,
) -> dict[str, str]:
    """Build the ``filter`` query parameter of one criteria list.

    Model fields dump under their aliases; a plain mapping carries its keys
    unchanged. ``None`` fields drop out. The result is empty when no
    criterion is set, so the parameter goes out only when needed.
    """
    if filters is None:
        return {}
    if isinstance(filters, BaseModel):
        dumped = filters.model_dump(exclude_none=True, by_alias=True)
    else:
        dumped = {key: value for key, value in filters.items() if value is not None}
    criteria: list[list[str]] = []
    for key, value in dumped.items():
        name = str(key)
        operator = "equals"
        for suffix, suffix_operator in SUFFIX_OPERATORS:
            if name.endswith(suffix):
                name = name[: -len(suffix)]
                operator = suffix_operator
                break
        criteria.append([name, operator, _criterion_value(value)])
    if not criteria:
        return {}
    return {"filter": json.dumps(criteria, separators=(",", ":"))}


class FunderFilters(BaseModel):
    """Filter fields of ``item-type=funder``.

    ``name`` and ``acronym`` are synonyms of the subfields ``name_name`` and
    ``name_acronym``; ``funderid`` is a synonym of ``id``. The client sends
    the short names the documentation lists first.
    """

    model_config = _SharedConfig

    name: str | None = None
    name_word: str | None = None
    acronym: str | None = Field(None, alias="name_acronym")
    acronym_word: str | None = Field(None, alias="name_acronym_word")
    country: str | None = None
    id: IntFilterValue = None
    date_modified: DateFilterValue = None
    date_modified_gte: DateFilterValue = None
    date_modified_lte: DateFilterValue = None


class PublisherFilters(BaseModel):
    """Filter fields of ``item-type=publisher``.

    ``name`` and ``acronym`` are synonyms of ``name_name`` and
    ``name_acronym``; ``publisherid`` is a synonym of ``id``.
    """

    model_config = _SharedConfig

    name: str | None = None
    name_word: str | None = None
    acronym: str | None = Field(None, alias="name_acronym")
    acronym_word: str | None = Field(None, alias="name_acronym_word")
    country: str | None = None
    id: IntFilterValue = None
    publication_count: IntFilterValue = None
    date_modified: DateFilterValue = None
    date_modified_gte: DateFilterValue = None
    date_modified_lte: DateFilterValue = None


class PublisherPolicyFilters(BaseModel):
    """Filter fields of ``item-type=publisher_policy``.

    ``publisher_policyid`` is a synonym of ``id``.
    ``open_access_prohibited`` takes the stored values ``yes`` and ``no``.
    """

    model_config = _SharedConfig

    internal_moniker: str | None = None
    internal_moniker_word: str | None = None
    contributors: str | None = None
    contributors_word: str | None = None
    open_access_prohibited: str | None = None
    publication_count: IntFilterValue = None
    id: IntFilterValue = None
    date_modified: DateFilterValue = None
    date_modified_gte: DateFilterValue = None
    date_modified_lte: DateFilterValue = None


class PublicationFilters(BaseModel):
    """Filter fields of ``item-type=publication``, the journal records.

    ``title`` and ``acronym`` are synonyms of ``title_title`` and
    ``title_acronym``; ``publicationid`` is a synonym of ``id``. ``issn``
    takes one ISSN, and ``publisher_id`` and ``publisher_policy_id`` take
    the numeric ids of the linked records.
    """

    model_config = _SharedConfig

    title: str | None = None
    title_word: str | None = None
    acronym: str | None = Field(None, alias="title_acronym")
    acronym_word: str | None = Field(None, alias="title_acronym_word")
    issn: str | None = None
    publication_type: str | None = Field(None, alias="type")
    publisher_id: IntFilterValue = None
    publisher_policy_id: IntFilterValue = None
    id: IntFilterValue = None
    date_modified: DateFilterValue = None
    date_modified_gte: DateFilterValue = None
    date_modified_lte: DateFilterValue = None


class RepositoryFilters(BaseModel):
    """Filter fields of ``item-type=repository``, the OpenDOAR directory."""

    model_config = _SharedConfig

    name: str | None = None
    name_word: str | None = None
    country: str | None = None
    id: IntFilterValue = None
    date_modified: DateFilterValue = None
    date_modified_gte: DateFilterValue = None
    date_modified_lte: DateFilterValue = None


__all__ = [
    "SUFFIX_OPERATORS",
    "PublicationFilters",
    "PublisherFilters",
    "PublisherPolicyFilters",
    "FunderFilters",
    "RepositoryFilters",
    "filter_param",
]
