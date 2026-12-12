"""Reduce a Boolean query to the words Yiigle can search.

The Yiigle search endpoint has no Boolean operators and no field codes: it
ANDs the whitespace-separated words of ``queryString`` across title,
abstract, and keywords, and treats ``OR`` as one more word to search for.
A Boolean query such as ``( rural OR village ) AND health`` would
therefore search the literal word ``OR`` and find nothing. Because every
word narrows the result, the first alternative of each group is the
closest faithful reading: :func:`search_terms` keeps that alternative,
drops the rest of the group and every ``NOT`` branch, and returns the
space-joined words the endpoint can search.
"""

import re

_TOKEN = re.compile(r'"([^"]*)"|“([^”]*)”|(\()|(\))|([^\s()"“”]+)')


def search_terms(query: str) -> str:
    """Return the words Yiigle should AND.

    Parenthesized groups keep their first term; alternatives after an
    ``OR`` and terms after a ``NOT`` are dropped; quoted phrases keep
    their words and lose the quotes. A query without operators returns
    unchanged except for collapsing whitespace.

    Raises:
        ValueError: The query reduces to no searchable words.
    """
    terms: list[str] = []
    depth = 0
    group_taken = False
    negate = False
    for match in _TOKEN.finditer(query or ""):
        phrase = match.group(1) if match.group(1) is not None else match.group(2)
        word = match.group(5)
        if match.group(3):
            depth += 1
            group_taken = False
            continue
        if match.group(4):
            depth = max(0, depth - 1)
            negate = negate and depth > 0
            if depth > 0:
                group_taken = False
            continue
        if phrase is None and word and word.upper() in {"AND", "OR", "NOT"}:
            negate = word.upper() == "NOT" or (negate and word.upper() == "OR")
            continue
        term = (phrase if phrase is not None else word or "").strip()
        if not term or negate or (depth and group_taken):
            if depth == 0:
                negate = False
            continue
        terms.append(term)
        group_taken = depth > 0
    words = " ".join(dict.fromkeys(terms))
    if not words:
        raise ValueError(f"Yiigle query {query!r} contains no searchable terms.")
    return words


__all__ = ["search_terms"]
