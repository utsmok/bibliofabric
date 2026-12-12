"""Helpers for the Solr-style query strings of the OAPEN REST search.

The ``query`` parameter carries free text plus ``field:value`` clauses.
These helpers quote the values correctly and name the fields the OAPEN
REST API guide documents. Other indexed fields stay usable through
:func:`term` and :func:`phrase`.
"""

from bibliofabric.exceptions import ConfigurationError

#: Characters that cannot appear inside a quoted Solr phrase.
_TERMINALS = frozenset('"\\')


def _quote_value(value: str, *, field: str) -> str:
    text = value.strip()
    if not text:
        raise ConfigurationError(f"The {field} search value must be non-empty.")
    if any(char in text for char in _TERMINALS):
        raise ConfigurationError(
            f"The {field} search value cannot contain '\"' or '\\', got {value!r}."
        )
    return text


def term(field: str, value: str) -> str:
    """Return ``field:value`` as a bare term clause (``handle:20.500.12657/62823``).

    Use this for values without whitespace; anything else needs
    :func:`phrase`.
    """
    text = _quote_value(value, field=field)
    if any(char.isspace() for char in text):
        raise ConfigurationError(
            f"The value for {field!r} contains whitespace; use "
            f"phrase({field!r}, ...) instead."
        )
    return f"{field}:{text}"


def phrase(field: str, value: str) -> str:
    """Return ``field:"value"`` as a quoted phrase clause."""
    text = _quote_value(value, field=field)
    return f'{field}:"{text}"'


def title(value: str) -> str:
    """Return the ``dc.title`` phrase clause."""
    return phrase("dc.title", value)


def collection(label: str) -> str:
    """Return the ``oapen.collection`` phrase clause (thematic and funding collections)."""
    return phrase("oapen.collection", label)


def funded_by(uuid: str) -> str:
    """Return the ``oapen.relation.isFundedBy`` clause for one funder UUID.

    Find funder UUIDs with a ``grantor.name`` search first; the OAPEN REST
    API guide documents the two-step flow.
    """
    return phrase("oapen.relation.isFundedBy", uuid)


def published_by(uuid: str) -> str:
    """Return the ``oapen.relation.isPublishedBy`` clause for one publisher UUID.

    Find publisher UUIDs with a ``publisher.name`` search first.
    """
    return phrase("oapen.relation.isPublishedBy", uuid)


def added_between(start: str, end: str) -> str:
    """Return a ``dc.date.accessioned_dt`` range clause (``YYYY-MM-DD`` dates).

    The accession date is when the record entered the repository, not the
    publication date.
    """
    return f"dc.date.accessioned_dt:[{start}T00:00:00Z TO {end}T23:59:59Z]"


def any_of(*clauses: str) -> str:
    """Join clauses with ``OR``; a single clause passes through unchanged."""
    if not clauses:
        raise ConfigurationError("any_of needs at least one clause.")
    if len(clauses) == 1:
        return clauses[0]
    return f"({' OR '.join(clauses)})"


def all_of(*clauses: str) -> str:
    """Join clauses with the implicit ``AND`` of the query string."""
    if not clauses:
        raise ConfigurationError("all_of needs at least one clause.")
    return " ".join(clauses)


__all__ = [
    "added_between",
    "all_of",
    "any_of",
    "collection",
    "funded_by",
    "phrase",
    "published_by",
    "term",
    "title",
]
