"""Parse the SRU search and explain answers of the VIAF search route."""

from typing import Any
from xml.etree.ElementTree import Element

from bibliofabric.exceptions import APIError

from .cluster import local_name, parse_cluster

SRU_NS = "{http://www.loc.gov/zing/srw/}"
EXPLAIN_NS = "{http://explain.z3950.org/dtd/2.0/}"


def _child(element: Element, name: str) -> Element | None:
    """Return the first child of ``element`` with local name ``name``."""
    for child in element:
        if local_name(child.tag) == name:
            return child
    return None


def _text(element: Element | None) -> str | None:
    """Return the stripped text of ``element``, or ``None``."""
    if element is None or element.text is None:
        return None
    stripped = element.text.strip()
    return stripped or None


def _int(element: Element | None) -> int | None:
    """Return the integer text of ``element``, or ``None``."""
    value = _text(element)
    return int(value) if value is not None and value.isdigit() else None


def parse_search_response(root: Element) -> dict[str, Any]:
    """Return one ``searchRetrieveResponse`` as a plain dict.

    Each ``record`` contributes ``recordPosition``, ``recordSchema``, and
    the parsed cluster under ``cluster``. The echoed request fields land
    under ``echoed`` when the answer carries them.
    """
    if local_name(root.tag) != "searchRetrieveResponse":
        raise APIError(
            f"VIAF answered a search with a {local_name(root.tag)!r} element "
            "instead of a searchRetrieveResponse."
        )
    result: dict[str, Any] = {
        "version": _text(_child(root, "version")),
        "numberOfRecords": _int(_child(root, "numberOfRecords")),
        "nextRecordPosition": _int(_child(root, "nextRecordPosition")),
        "records": [],
    }
    records = _child(root, "records")
    if records is not None:
        for record in records:
            if local_name(record.tag) != "record":
                continue
            entry: dict[str, Any] = {
                "recordPosition": _int(_child(record, "recordPosition")),
                "recordSchema": _text(_child(record, "recordSchema")),
            }
            record_data = _child(record, "recordData")
            if record_data is not None:
                fragment = _child(record_data, "VIAFCluster")
                if fragment is not None:
                    entry["cluster"] = parse_cluster(fragment)
            result["records"].append(entry)
    echoed = _child(root, "echoedSearchRetrieveRequest")
    if echoed is not None:
        result["echoed"] = {
            "query": _text(_child(echoed, "query")),
            "startRecord": _int(_child(echoed, "startRecord")),
            "maximumRecords": _int(_child(echoed, "maximumRecords")),
            "recordSchema": _text(_child(echoed, "recordSchema")),
            "sortKeys": _text(_child(echoed, "sortKeys")),
        }
    return result


def parse_explain(root: Element) -> dict[str, Any]:
    """Return the server facts of one SRU ``explain`` answer."""
    explain = root.find(f".//{EXPLAIN_NS}explain")
    if explain is None:
        raise APIError("VIAF answered operation=explain without an explain element.")
    server = explain.find(f"{EXPLAIN_NS}serverInfo")
    database = server.find(f"{EXPLAIN_NS}database") if server is not None else None
    database_info = explain.find(f"{EXPLAIN_NS}databaseInfo")
    indexes = [
        _text(index.find(f"{EXPLAIN_NS}title")) or ""
        for index in explain.findall(f".//{EXPLAIN_NS}index")
    ]
    num_records: int | None = None
    if database is not None:
        raw = database.get("numRecs") or ""
        digits = raw.replace(",", "")
        if digits.isdigit():
            num_records = int(digits)
    return {
        "host": _text(server.find(f"{EXPLAIN_NS}host")) if server is not None else None,
        "port": _int(server.find(f"{EXPLAIN_NS}port")) if server is not None else None,
        "database": _text(database),
        "num_records": num_records,
        "last_update": database.get("lastUpdate") if database is not None else None,
        "title": (
            _text(database_info.find(f"{EXPLAIN_NS}title"))
            if database_info is not None
            else None
        ),
        "description": (
            _text(database_info.find(f"{EXPLAIN_NS}description"))
            if database_info is not None
            else None
        ),
        "indexes": [name for name in indexes if name],
    }


__all__ = ["parse_explain", "parse_search_response"]
