"""Pydantic models for Wanfang records and filter criteria."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from bibliofabric import SafeList, SafeStr

#: Landing pages live per resource kind on d.wanfangdata.com.cn.
PAGE_KINDS: dict[str, str] = {
    "Periodical": "periodical",
    "Thesis": "thesis",
    "Conference": "conference",
}


def field_value(value: Any) -> Any:
    """Unwrap ``{"stringValue": …}``-style field values.

    The published reference writes every field as a protobuf-style
    wrapper; the live API returns plain values. A ``listValue`` wrapper
    becomes a Python list; an unknown wrapper shape becomes ``None``.
    """
    if not isinstance(value, dict):
        return value
    if "listValue" in value:
        inner = value["listValue"] or {}
        return [field_value(item) for item in inner.get("values") or []]
    for key in ("stringValue", "numberValue", "boolValue", "intValue", "doubleValue"):
        if key in value:
            return value[key]
    return None


def _texts(value: Any) -> list[str]:
    """Return every non-empty text of one unwrapped field value."""
    values = value if isinstance(value, list) else [value]
    return [
        str(item).strip() for item in values if item is not None and str(item).strip()
    ]


def _first(value: Any) -> str:
    texts = _texts(value)
    return texts[0] if texts else ""


def _authors(value: Any) -> list[str]:
    """Return the author names, Chinese forms first.

    Chinese names are followed by their pinyin spellings in the same
    order; keeping both would list every author twice in an export, so
    the pinyin duplicates are dropped when Chinese names exist.
    """
    names = _texts(value)
    chinese = [
        name for name in names if any("\u4e00" <= char <= "\u9fff" for char in name)
    ]
    return chinese or names


def _int_or_none(value: Any) -> int | None:
    """Coerce one field value to ``int``; anything else becomes ``None``."""
    texts = _texts(value)
    if not texts:
        return None
    try:
        return int(float(texts[0]))
    except ValueError:
        return None


#: Wire keys the typed fields of :class:`WanfangWork` already carry.
_TYPED_WIRE_KEYS = frozenset(
    {
        "resourceType",
        "resource_type",
        "Type",
        "Id",
        "Title",
        "Creator",
        "PublishYear",
        "Volum",
        "Issue",
        "Page",
        "DOI",
        "ISSN",
        "Keywords",
        "Abstract",
        "CitedCount",
        "Language",
        "IsOA",
        "CorePeriodical",
        "Fund",
    }
)


def work_url(resource_type: str, id: str) -> str:
    """Return the Wanfang landing page of one record.

    Journal articles, theses, and conference papers have kind pages;
    other kinds fall back to the periodical page form.
    """
    kind = PAGE_KINDS.get(resource_type, "periodical")
    return f"https://d.wanfangdata.com.cn/{kind}/{id}"


class WanfangWork(BaseModel):
    """One Wanfang record, flattened from the fields map of the API.

    The API writes each document either as the documented envelope
    (``resource_type`` with a ``fields`` map of protobuf-style wrappers)
    or, as the live search answers today, with the same fields as plain
    values under the resource type key (``"Periodical": {...}``). The
    model accepts both and exposes the fields that carry data. Every
    field is optional in the wire sense: a collection that lacks a field
    leaves it at its default. The full unwrapped field map stays in
    :attr:`fields`.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    resource_type: SafeStr = Field(default="", alias="resourceType")
    id: SafeStr = Field(default="", alias="Id")
    title: SafeStr = Field(default="", alias="Title")
    creator: SafeList[str] = Field(default_factory=list, alias="Creator")
    year: int | None = Field(default=None, alias="PublishYear")
    venue: SafeStr = ""
    volume: SafeStr = Field(default="", alias="Volum")
    issue: SafeStr = Field(default="", alias="Issue")
    pages: SafeStr = Field(default="", alias="Page")
    doi: SafeStr = Field(default="", alias="DOI")
    issn: SafeStr = Field(default="", alias="ISSN")
    keywords: SafeList[str] = Field(default_factory=list, alias="Keywords")
    abstract: SafeStr = Field(default="", alias="Abstract")
    cited_by_count: int | None = Field(default=None, alias="CitedCount")
    language: SafeStr = Field(default="", alias="Language")
    is_oa: bool | None = Field(default=None, alias="IsOA")
    core_journal: SafeList[str] = Field(default_factory=list, alias="CorePeriodical")
    fund: SafeStr = Field(default="", alias="Fund")
    fields: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="before")
    @classmethod
    def _flatten(cls, data: Any) -> Any:
        """Merge both wire shapes into one flat record."""
        if not isinstance(data, dict):
            return data
        resource_type = str(
            data.get("resourceType")
            or data.get("resource_type")
            or data.get("Type")
            or ""
        )
        fields = data.get("fields")
        if not isinstance(fields, dict) or not fields:
            nested = data.get(resource_type) if resource_type else None
            if isinstance(nested, dict) and nested:
                fields = nested
        if not isinstance(fields, dict):
            fields = {}
        flat = {key: field_value(value) for key, value in fields.items()}
        record: dict[str, Any] = {"resource_type": resource_type, "fields": flat}
        record["id"] = _first(flat.get("Id")) or str(data.get("id") or "")
        record["title"] = _first(flat.get("Title"))
        record["creator"] = _authors(flat.get("Creator"))
        record["year"] = _int_or_none(flat.get("PublishYear"))
        record["venue"] = _venue(resource_type, flat)
        record["cited_by_count"] = _int_or_none(flat.get("CitedCount"))
        record["volume"] = _first(flat.get("Volum"))
        record["issue"] = _first(flat.get("Issue"))
        record["pages"] = _first(flat.get("Page"))
        record["doi"] = _first(flat.get("DOI"))
        record["issn"] = _first(flat.get("ISSN"))
        record["keywords"] = _texts(flat.get("Keywords"))
        record["abstract"] = _first(flat.get("Abstract"))
        record["language"] = _first(flat.get("Language"))
        record["core_journal"] = _texts(flat.get("CorePeriodical"))
        record["fund"] = _first(flat.get("Fund"))
        oa = flat.get("IsOA")
        record["is_oa"] = oa if isinstance(oa, bool) else None
        # Drop the wire keys the typed fields already carry, so pydantic
        # never sees a raw list next to its coerced form; the rest of the
        # field map (publish dates, organizations, degrees, and so on)
        # lands in model_extra.
        return {
            key: value for key, value in flat.items() if key not in _TYPED_WIRE_KEYS
        } | record

    @property
    def url(self) -> str:
        """The landing page of the record on d.wanfangdata.com.cn."""
        return work_url(self.resource_type, self.id)


class WanfangFilter(BaseModel):
    """One Solr-style filter of a search, the ``fq`` of the API.

    ``value`` may carry a mapping value or a Boolean expression such as
    ``(Periodical OR Thesis)``.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    field: SafeStr
    value: SafeStr
    tags: SafeList[str] = Field(default_factory=list)


class WanfangFilters(BaseModel):
    """The filter list of one search."""

    filters: SafeList[WanfangFilter] = Field(default_factory=list)


#: The resource types the default collections produce.
ResourceType = Literal["Periodical", "Thesis", "Conference"]


def _venue(resource_type: str, flat: dict[str, Any]) -> str:
    """Return the venue label of one record.

    Journal articles carry the journal title; conference papers the
    meeting title; theses the degree-granting organization and the
    degree.
    """
    if resource_type == "Thesis":
        parts = [_first(flat.get("OriginalOrganization")), _first(flat.get("Degree"))]
        return " ".join(part for part in parts if part)
    return _first(flat.get("PeriodicalTitle")) or _first(flat.get("MeetingTitle"))


__all__ = [
    "ResourceType",
    "WanfangFilter",
    "WanfangFilters",
    "WanfangWork",
    "field_value",
    "work_url",
]
