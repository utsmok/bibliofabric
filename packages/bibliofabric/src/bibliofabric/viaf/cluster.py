"""Parse the VIAFCluster XML of the cluster routes into plain dicts.

The cluster routes answer one ``VIAFCluster`` element in the
``http://viaf.org/viaf/terms#`` namespace, both standalone (``/viaf/{id}``)
and embedded in the ``recordData`` of an SRU search answer. The parser turns
that element into the dict shape :class:`bibliofabric.viaf.ViafCluster` and
:class:`bibliofabric.viaf.ViafBriefCluster` validate, so the models never see
XML. The per-heading ``links``/``match`` elements (thousands per cluster)
carry no identity data and are dropped.
"""

from typing import Any
from xml.etree.ElementTree import Element

#: Local names of wrapper elements the parser replaces with the list of
#: their children (``dates`` becomes the list of ``date`` dicts, and so on).
_WRAPPERS = {
    "dates": "date",
    "history": "ht",
    "x400s": "x400",
    "x500s": "x500",
    "xLinks": "xLink",
}

#: Elements whose ``data`` children become the value directly.
_DATA_GROUPS = frozenset(
    {
        "countries",
        "coauthors",
        "covers",
        "fieldOfActivity",
        "ISBNs",
        "languageOfEntity",
        "nationalityOfEntity",
        "occupation",
        "publishers",
        "RecFormats",
        "RelatorCodes",
    }
)


#: Local names whose children the parser always wraps in a list, because
#: the XML repeats them in richer clusters and SafeList leaves single
#: dicts untouched on purpose.
_LIST_CHILDREN = frozenset(
    {"data", "ht", "mainHeadingEl", "source", "sources", "subfield", "work", "xLink"}
)


def local_name(tag: str) -> str:
    """Return the local name of one ElementTree tag."""
    return tag.rsplit("}", 1)[-1]


def _children(element: Element, name: str) -> list[Element]:
    """Return the children of ``element`` with local name ``name``."""
    return [child for child in element if local_name(child.tag) == name]


def parse_element(element: Element) -> Any:
    """Return one element as its text, or as a dict of its data.

    A leaf without attributes returns its stripped text (``None`` when
    empty). Otherwise attributes (namespace-qualified ones excepted) become
    dict keys, the text becomes ``text``, and repeated children become
    lists.
    """
    grouped: dict[str, Any] = {}
    for child in element:
        name = local_name(child.tag)
        if name == "links":  # match-provenance lists of thousands of entries
            continue
        value = parse_element(child)
        if name in grouped:
            existing = grouped[name]
            if isinstance(existing, list):
                existing.append(value)
            else:
                grouped[name] = [existing, value]
        else:
            grouped[name] = value
    for name in _LIST_CHILDREN:
        if name in grouped and not isinstance(grouped[name], list):
            grouped[name] = [grouped[name]]
    text = (element.text or "").strip()
    attrs = {key: value for key, value in element.attrib.items() if "}" not in key}
    if not grouped and not attrs:
        return text or None
    data: dict[str, Any] = dict(attrs)
    if text:
        data["text"] = text
    data.update(grouped)
    return data


def _as_list(value: Any) -> list[Any]:
    """Return ``value`` as a list; a single dict or str becomes a one-item list."""
    if isinstance(value, list):
        return value
    return [value] if value is not None else []


def parse_cluster(root: Element) -> dict[str, Any]:
    """Return one ``VIAFCluster`` element as a plain dict.

    Works for the full cluster and for the BriefVIAF subset, which carries
    only ``viafID``, ``nameType``, ``mainHeadings``, and ``titles``.
    """
    cluster: dict[str, Any] = {}
    for child in root:
        name = local_name(child.tag)
        if name in {"links", "Document"}:  # no identity data
            continue
        if name == "mainHeadings":
            grouped = {
                key: _as_list(value)
                for key, value in (parse_element(child) or {}).items()
            }
            cluster[name] = grouped
        elif name in _WRAPPERS:
            cluster[name] = _as_list((parse_element(child) or {}).get(_WRAPPERS[name]))
        elif name in _DATA_GROUPS:
            cluster[name] = _as_list((parse_element(child) or {}).get("data"))
        elif name == "titles":
            titles = parse_element(child) or {}
            titles["work"] = _as_list(titles.get("work"))
            cluster[name] = titles
        elif name == "sources":
            cluster[name] = _as_list((parse_element(child) or {}).get("source"))
        elif name in cluster:
            cluster[name] = _as_list(cluster[name]) + [parse_element(child)]
        else:
            cluster[name] = parse_element(child)
    return cluster


__all__ = ["local_name", "parse_cluster", "parse_element"]
