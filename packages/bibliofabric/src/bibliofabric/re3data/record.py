"""Parsers for the two re3data v40 XML bodies.

The list route answers ``<list>`` with flat ``<repository>`` summary
elements. The detail route answers ``<r3d:re3data>`` in the schema 4.0
namespace (``http://www.re3data.org/schema/4-0``). Both parsers turn the
element trees into plain dicts that the pydantic models accept: namespace
prefixes are stripped, element attributes keep their names behind an ``@``
prefix, and an element that carries text and attributes stores its text
under the key ``text``.
"""

from typing import Any
from xml.etree import ElementTree

#: Local name of the detail route's root element.
_RE3DATA_ROOT = "re3data"

#: Local name of one record, in the list and in the detail body.
_REPOSITORY = "repository"

#: Local name of the list route's root element.
_LIST_ROOT = "list"


def _local(tag: str) -> str:
    """Return the tag name without its namespace."""
    return tag.rsplit("}", 1)[-1]


def _element_value(element: ElementTree.Element) -> Any:
    """Turn one element into a dict of children and attributes, or plain text.

    An element without children and attributes becomes its stripped text. A
    text-only element with attributes keeps the text under ``"text"``.
    Repeated children collapse into a list after the first one.
    """
    data: dict[str, Any] = {}
    for child in element:
        key = _local(child.tag)
        value = _element_value(child)
        if key in data and isinstance(data[key], list):
            data[key].append(value)
        elif key in data:
            data[key] = [data[key], value]
        else:
            data[key] = value
    for name, value in element.attrib.items():
        data[f"@{_local(name)}"] = value
    if not data:
        return (element.text or "").strip()
    if element.text and element.text.strip():
        data["text"] = element.text.strip()
    return data


def parse_repository_list(root: ElementTree.Element) -> dict[str, Any]:
    """Parse the ``<list>`` root of the list route into summary dicts."""
    if _local(root.tag) != _LIST_ROOT:
        raise ElementTree.ParseError(
            f"expected <{_LIST_ROOT}> root, got <{_local(root.tag)}>."
        )
    repositories = [
        _element_value(element)
        for element in root
        if _local(element.tag) == _REPOSITORY
    ]
    return {"repositories": repositories}


def parse_repository(root: ElementTree.Element) -> dict[str, Any]:
    """Parse the ``<r3d:re3data>`` root of the detail route into one dict."""
    if _local(root.tag) != _RE3DATA_ROOT:
        raise ElementTree.ParseError(
            f"expected <{_RE3DATA_ROOT}> root, got <{_local(root.tag)}>."
        )
    repositories = [element for element in root if _local(element.tag) == _REPOSITORY]
    if len(repositories) != 1:
        raise ElementTree.ParseError(
            f"detail body holds {len(repositories)} <{_REPOSITORY}> elements; expected one."
        )
    return _element_value(repositories[0])


__all__ = ["parse_repository", "parse_repository_list"]
