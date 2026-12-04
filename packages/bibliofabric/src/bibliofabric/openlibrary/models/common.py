"""Models shared by the Open Library record models."""

from typing import Annotated, Any

from pydantic import BaseModel, BeforeValidator, ConfigDict

from bibliofabric import SafeList, SafeStr


def _text_value(value: Any) -> Any:
    """Flatten Open Library text objects to their ``value`` string.

    Fields such as ``description``, ``notes``, ``bio``, and
    ``first_sentence`` arrive either as a plain string or as
    ``{"type": "/type/text", "value": "…"}``.
    """
    if isinstance(value, dict):
        return value.get("value", "")
    return value


SafeText = Annotated[str, BeforeValidator(_text_value)]
"""Text field that accepts a plain string or an Open Library text object."""


class TypeKey(BaseModel):
    """An Open Library type reference: ``{"key": "/type/work"}``."""

    key: SafeStr | None = None

    model_config = ConfigDict(extra="allow")


def _type_key_value(value: Any) -> Any:
    """Wrap a bare type string (``"author"``) into its key object."""
    if isinstance(value, str):
        return {"key": value}
    return value


TypeRef = Annotated[TypeKey, BeforeValidator(_type_key_value)]
"""Type reference that accepts ``{"key": …}`` or a bare string."""


class Timestamp(BaseModel):
    """A record creation or modification stamp.

    The ``type`` member arrives as a plain string (``/type/datetime``).
    """

    type: SafeStr | None = None
    created: SafeStr | None = None
    value: SafeStr | None = None

    model_config = ConfigDict(extra="allow")


class NameRef(BaseModel):
    """A bare key reference, ``{"key": "/authors/OL34184A"}``."""

    key: SafeStr | None = None

    model_config = ConfigDict(extra="allow")


class Contributor(BaseModel):
    """A named contributor of an edition and the role they had."""

    name: SafeStr | None = None
    role: SafeStr | None = None

    model_config = ConfigDict(extra="allow")


class Link(BaseModel):
    """A web link of a record."""

    title: SafeStr | None = None
    url: SafeStr | None = None

    model_config = ConfigDict(extra="allow")


class Excerpt(BaseModel):
    """An excerpt of a work."""

    text: SafeText | None = None
    notes: SafeText | None = None

    model_config = ConfigDict(extra="allow")


def key_list(values: Any) -> Any:
    """Flatten a list of key objects to their key strings.

    The read API serves some reference lists (for example edition
    ``languages``) as ``[{"key": "/languages/eng"}]`` and search answers the
    same values as bare strings. This keeps one ``SafeList[str]`` field for
    both.
    """
    if isinstance(values, list):
        flattened = []
        for value in values:
            if isinstance(value, dict):
                flattened.append(value.get("key", ""))
            else:
                flattened.append(value)
        return flattened
    return values


KeyList = Annotated[SafeList[str], BeforeValidator(key_list)]
"""String list that also accepts ``{"key": …}`` objects."""


__all__ = [
    "Contributor",
    "TypeRef",
    "Excerpt",
    "KeyList",
    "Link",
    "NameRef",
    "SafeText",
    "Timestamp",
    "TypeKey",
]
