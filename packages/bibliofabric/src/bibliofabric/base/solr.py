"""Parse the XML answers of the BASE HTTP interface into plain dicts.

The interface answers with the XML response format of the underlying Solr
index: a ``<response>`` root whose ``responseHeader`` echoes the request,
whose ``result`` element carries ``numFound``, ``start``, ``maxScore``, and
the ``<doc>`` records, and whose ``facet_counts`` section carries facet
breakdowns. The repository routes answer plain ``<collection>`` and
``<repository>`` trees. The parsers turn all of that into the dict shapes
that :class:`bibliofabric.base.BaseUnwrapper` reads and that the pydantic
models validate, so the models never see XML.

An ``<error>`` root (for example
``<error>Collection 'xyz' not found!</error>``) raises :class:`APIError`.
"""

from typing import Any
from xml.etree.ElementTree import Element

from bibliofabric.exceptions import APIError


def parse_search_response(root: Element) -> dict[str, Any]:
    """Return the ``<response>`` tree as a dict of named parts.

    ``responseHeader`` becomes a dict, ``result`` becomes
    ``{"numFound", "start", "maxScore", "docs"}`` with ``docs`` a list of
    record dicts, and every other named child (``facet_counts`` and the
    Solr bookkeeping sections) becomes its parsed value.
    """
    if root.tag == "error":
        message = root.text.strip() if root.text else root.get("msg", "")
        raise APIError(f"BASE answered with an error body: {message}")
    body: dict[str, Any] = {}
    for child in root:
        name = child.get("name")
        if name is None:
            continue
        if child.tag == "result":
            body[name] = _parse_result(child)
        else:
            body[name] = _parse_value(child)
    return body


def parse_repository_list(root: Element) -> dict[str, Any]:
    """Return a ``ListRepositories`` answer as
    ``{"collection_name": str | None, "repositories": [dict, ...]}``.
    """
    if root.tag == "error":
        message = root.text.strip() if root.text else root.get("msg", "")
        raise APIError(f"BASE answered with an error body: {message}")
    repositories: list[dict[str, Any]] = []
    collection_name: str | None = None
    list_node = root.find("list_repositories")
    if list_node is not None:
        repositories.extend(
            _parse_element_tree(node) for node in list_node.findall("repository")
        )
    name_node = root.find("collection_name")
    if name_node is not None and name_node.text:
        collection_name = name_node.text.strip()
    return {"collection_name": collection_name, "repositories": repositories}


def parse_repository_profile(root: Element) -> dict[str, Any]:
    """Return a ``ListProfile`` answer (a ``<repository>`` tree) as a dict."""
    if root.tag == "error":
        message = root.text.strip() if root.text else root.get("msg", "")
        raise APIError(f"BASE answered with an error body: {message}")
    return _parse_element_tree(root)


def _parse_result(node: Element) -> dict[str, Any]:
    """Return one ``<result>`` element as ``{"numFound", "start",
    "maxScore", "docs"}``."""
    result: dict[str, Any] = {
        "numFound": _int_or_none(node.get("numFound")),
        "start": _int_or_none(node.get("start")),
        "maxScore": _float_or_none(node.get("maxScore")),
        "docs": [parse_doc(doc) for doc in node.findall("doc")],
    }
    return result


def parse_doc(node: Element) -> dict[str, Any]:
    """Return one ``<doc>`` record as a dict of field name to value.

    ``<str>``, ``<int>``, ``<bool>``, and ``<date>`` children become their
    scalar value (dates stay strings; the models parse them); ``<arr>``
    children become a list of scalar values.
    """
    record: dict[str, Any] = {}
    for child in node:
        name = child.get("name")
        if name is None:
            continue
        record[name] = _parse_value(child)
    return record


def _parse_element_tree(node: Element) -> dict[str, Any]:
    """Return the named children of one plain tree element as a dict."""
    record: dict[str, Any] = {}
    for child in node:
        if child.tag == "repository":
            record.setdefault("repositories", []).append(_parse_element_tree(child))
            continue
        record[child.tag] = _parse_scalar(child)
    return record


def _parse_value(node: Element) -> Any:
    """Return the typed value of one Solr value element."""
    if node.tag == "arr":
        return [_parse_scalar(child) for child in node]
    if node.tag == "lst":
        return _parse_lst(node)
    return _parse_scalar(node)


def _parse_lst(node: Element) -> dict[str, Any]:
    """Return one named ``<lst>`` section as a dict of its named children."""
    section: dict[str, Any] = {}
    for child in node:
        name = child.get("name")
        if name is not None:
            section[name] = _parse_value(child)
    return section


def _parse_scalar(node: Element) -> Any:
    """Return the scalar value of one ``<str>``, ``<int>``, ``<long>``,
    ``<float>``, ``<double>``, ``<bool>``, ``<date>``, or plain element."""
    text = node.text.strip() if node.text else ""
    if not text:
        return None
    if node.tag in ("int", "long"):
        return _int_or_none(text)
    if node.tag in ("float", "double"):
        return _float_or_none(text)
    if node.tag == "bool":
        return text == "true"
    return text


def _int_or_none(value: str | None) -> int | None:
    if value is None or not value.strip():
        return None
    try:
        return int(value)
    except ValueError:
        return None


def _float_or_none(value: str | None) -> float | None:
    if value is None or not value.strip():
        return None
    try:
        return float(value)
    except ValueError:
        return None


__all__ = [
    "parse_doc",
    "parse_repository_list",
    "parse_repository_profile",
    "parse_search_response",
]
