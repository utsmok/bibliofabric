"""Build NSSD search expressions from plain Boolean queries.

The NSSD search route only answers rows for its field-coded expression
language: every search term must appear as ``IKTE="term"`` (title),
``IKST="term"`` (subject terms) or ``IKSE="term"`` (abstract), and a bare
word such as ``数字治理`` matches nothing. :func:`search_expression` turns a
plain Boolean query into that form, one coded group per term joined the way
the user wrote them, so a search for ``乡村振兴 AND 数字治理`` searches both
fields of both terms. A query that already carries field codes passes
through unchanged, so hand-written NSSD expressions keep working.
"""

import re

#: The field codes of one search term: title, subject terms, abstract.
FIELD_CODES = ("IKTE", "IKST", "IKSE")

_TOKEN = re.compile(r'"([^"]*)"|“([^”]*)”|(\()|(\))|([^\s()"“”]+)')


def is_expression(query: str) -> bool:
    """Return ``True`` when the query already carries NSSD field codes."""
    return any(f'{code}="' in query for code in FIELD_CODES)


def search_expression(query: str) -> str:
    """Return the field-coded expression for ``query``.

    Plain terms become ``(<code>="term" OR ... )`` groups over the three
    search fields; ``AND``, ``OR``, and ``NOT`` operators and parentheses
    pass through; adjacent terms without an operator are joined with
    ``AND``. Quoted phrases keep their words and lose the quotes. A query
    that already contains field codes (see :func:`is_expression`) returns
    unchanged.

    Raises:
        ValueError: The query contains search terms but reduces to an
            empty expression (for example ``""`` or ``"()"``).
    """
    text = (query or "").strip()
    if not text:
        raise ValueError("NSSD query is empty.")
    if is_expression(text):
        return text
    parts: list[str] = []
    previous = ""
    terms = 0
    for match in _TOKEN.finditer(text):
        phrase = match.group(1) if match.group(1) is not None else match.group(2)
        word = match.group(5)
        if match.group(3):
            token, kind = "(", "open"
        elif match.group(4):
            token, kind = ")", "close"
        elif phrase is None and word and word.upper() in {"AND", "OR", "NOT"}:
            token, kind = word.upper(), "operator"
        else:
            term = re.sub(
                r'["\\]', "", phrase if phrase is not None else word or ""
            ).strip()
            if not term:
                continue
            token, kind = _term_group(term), "term"
            terms += 1
        if kind in {"term", "open"} and previous in {"term", "close"}:
            parts.append("AND")
        if kind == "operator" and token == "NOT" and previous in {"term", "close"}:
            parts.append("AND")
        parts.append(token)
        previous = kind
    if not terms:
        raise ValueError(f"NSSD query {query!r} contains no searchable terms.")
    expression = " ".join(parts)
    return expression.replace("( ", "(").replace(" )", ")")


def _term_group(term: str) -> str:
    """Return the coded group that searches ``term`` on all three fields."""
    alternatives = " OR ".join(f'{code}="{term}"' for code in FIELD_CODES)
    return f"({alternatives})"


__all__ = ["FIELD_CODES", "is_expression", "search_expression"]
