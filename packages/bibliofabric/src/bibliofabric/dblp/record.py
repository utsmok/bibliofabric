"""Parser for the DBLP per-record XML page (``/rec/{key}.xml``).

Each record page holds one child element below the ``<dblp>`` root. The
element name is the publication type (``article``, ``inproceedings``,
``phdthesis``, ``www``, and so on), its attributes carry ``key`` and
``mdate``, and its children carry the fields. Repeated ``author`` elements
become author refs, repeated ``ee`` and ``url`` elements become lists.
"""

from typing import Any
from xml.etree import ElementTree

import httpx

from bibliofabric.exceptions import ValidationError

#: Tags parsed into lists of author refs.
_AUTHOR_TAGS = frozenset({"author", "editor"})

#: Tags parsed into string lists.
_LIST_TAGS = frozenset({"ee", "url"})


def parse_record(
    xml: str,
    *,
    request: httpx.Request | None = None,
    response: httpx.Response | None = None,
) -> dict[str, Any]:
    """Parse one record page into a dict for
    :class:`bibliofabric.dblp.models.PublicationRecord`.

    Raises :class:`bibliofabric.exceptions.ValidationError` when the body is
    not one DBLP record element.
    """
    try:
        root = ElementTree.fromstring(xml)
    except ElementTree.ParseError as error:
        raise ValidationError(
            "DBLP answered the record route with a body that is not XML.",
            raw=xml,
            error=error,
            model_name="PublicationRecord",
            request=request,
            response=response,
        ) from None
    if root.tag != "dblp":
        raise ValidationError(
            f"DBLP record page root element is <{root.tag}>; expected <dblp>.",
            raw=xml,
            error=ValueError(f"expected <dblp> root element, got <{root.tag}>"),
            model_name="PublicationRecord",
            request=request,
            response=response,
        )
    records = list(root)
    if len(records) != 1:
        raise ValidationError(
            f"DBLP record page holds {len(records)} records; expected one.",
            raw=xml,
            error=ValueError("expected exactly one record element"),
            model_name="PublicationRecord",
            request=request,
            response=response,
        )
    element = records[0]
    data: dict[str, Any] = {
        "key": element.get("key", ""),
        "mdate": element.get("mdate"),
        "pubtype": element.tag,
    }
    for child in element:
        if child.tag in _AUTHOR_TAGS:
            data.setdefault("authors", []).append(
                {
                    "text": child.text or "",
                    "@pid": child.get("pid"),
                    "@orcid": child.get("orcid"),
                }
            )
        elif child.tag in _LIST_TAGS:
            data.setdefault(child.tag, []).append(child.text or "")
        elif child.tag == "title":
            text = "".join(child.itertext())
            if text.strip():
                data[child.tag] = text
        elif child.text and child.text.strip():
            data[child.tag] = child.text
    return data


__all__ = ["parse_record"]
