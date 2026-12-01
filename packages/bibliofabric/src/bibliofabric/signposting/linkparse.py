"""Readers for RFC 8288 ``Link`` headers and RFC 9264 link set bodies.

``bibliofabric.paging.parse_link_header`` maps each relation token to the
URL of its first link, which is all paging needs. Signposting needs every
link (a landing page carries several ``author`` and ``item`` links) and the
``type`` and ``profile`` attributes, so this module parses every entry in
order and keeps the core helper for the plain relation-to-URL mapping that
:class:`~bibliofabric.signposting.models.SignpostingResult` exposes as
``link_urls``.
"""

from urllib.parse import urljoin

from bibliofabric.paging import parse_link_header

from .models import SignpostingLink, SignpostingLinkset, SignpostingLinksetGroup

_KNOWN_ATTRIBUTES = frozenset(
    {"rel", "type", "profile", "anchor", "href", "media_type"}
)

#: Shortest possible quoted value (an opening and a closing quote).
_MIN_QUOTED_LENGTH = 2


def parse_links(value: str | None, base_url: str) -> list[SignpostingLink]:
    """Parse every link of an RFC 8288 header value, resolved against ``base_url``.

    One entry with several space-separated ``rel`` tokens produces one link
    per token. Relative ``href`` and ``anchor`` values resolve against
    ``base_url``. Attribute names are case-insensitive; entries without a
    URL or a ``rel`` parameter contribute nothing, and a ``None`` or empty
    value parses to an empty list.
    """
    return [
        link
        for href, attributes in _entries(value)
        for link in _one_entry(href, attributes, base_url)
    ]


def _one_entry(
    href: str, attributes: dict[str, str], base_url: str
) -> list[SignpostingLink]:
    """Build the links of one header entry, one per ``rel`` token."""
    rel = attributes.get("rel")
    if not rel:
        return []
    extras = {
        name: target
        for name, target in attributes.items()
        if name not in _KNOWN_ATTRIBUTES
    }
    return [
        SignpostingLink(
            href=urljoin(base_url, href),
            rel=token,
            media_type=attributes.get("type"),
            profile=attributes.get("profile"),
            anchor=(
                urljoin(base_url, attributes["anchor"])
                if attributes.get("anchor")
                else None
            ),
            **extras,
        )
        for token in rel.split()
    ]


def link_urls(value: str | None) -> dict[str, str]:
    """Return the plain ``rel``-to-URL map of a ``Link`` header value.

    The first entry of each relation token wins, the
    :func:`bibliofabric.paging.parse_link_header` contract.
    """
    return parse_link_header(value)


def linkset_from_links(
    links: list[SignpostingLink], document_url: str
) -> SignpostingLinkset:
    """Group parsed links of an ``application/linkset`` body by their anchor.

    Links without an ``anchor`` attribute belong to the context of the link
    set document itself (RFC 9264, Section 4), so their group anchor is
    ``document_url``.
    """
    groups: dict[str, SignpostingLinksetGroup] = {}
    for link in links:
        anchor = link.anchor or document_url
        group = groups.get(anchor)
        if group is None:
            group = SignpostingLinksetGroup(anchor=anchor)
            groups[anchor] = group
        group.links.append(link)
    return SignpostingLinkset(groups=list(groups.values()))


def _entries(value: str | None) -> list[tuple[str, dict[str, str]]]:
    """Split a ``Link`` header value into ``(href, attributes)`` pairs.

    Entries are separated by commas that sit outside ``<...>`` and quoted
    strings; parameters are separated by semicolons under the same rule, as
    RFC 8288 Section 3 prescribes. Attribute names are lower-cased and
    unquoted values keep their case.
    """
    if value is None or not value.strip():
        return []
    parsed: list[tuple[str, dict[str, str]]] = []
    for entry in _split_top_level(value, ","):
        if not entry.startswith("<"):
            continue
        end = entry.find(">")
        if end == -1:
            continue
        href = entry[1:end].strip()
        if not href:
            continue
        attributes: dict[str, str] = {}
        for parameter in _split_top_level(entry[end + 1 :], ";"):
            name, _, target = parameter.partition("=")
            name = name.strip().lower()
            if not name:
                continue
            target = target.strip()
            if (
                len(target) >= _MIN_QUOTED_LENGTH
                and target.startswith('"')
                and target.endswith('"')
            ):
                target = target[1:-1]
            attributes[name] = target
        parsed.append((href, attributes))
    return parsed


def _split_top_level(value: str, separator: str) -> list[str]:
    """Split on ``separator`` occurrences outside ``<...>`` and quoted strings."""
    parts: list[str] = []
    current: list[str] = []
    depth = 0
    in_quotes = False
    escaped = False
    for char in value:
        if escaped:
            current.append(char)
            escaped = False
            continue
        if in_quotes:
            if char == "\\":
                escaped = True
                current.append(char)
                continue
            if char == '"':
                in_quotes = False
            current.append(char)
            continue
        if char == "<":
            depth += 1
        elif char == ">":
            depth = max(depth - 1, 0)
        elif depth == 0 and char == '"':
            in_quotes = True
        if char == separator and depth == 0 and not in_quotes:
            parts.append("".join(current).strip())
            current = []
        else:
            current.append(char)
    tail = "".join(current).strip()
    if tail:
        parts.append(tail)
    return parts


__all__ = ["link_urls", "linkset_from_links", "parse_links"]
