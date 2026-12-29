"""Errors of the full-text lookup that tell its two misses apart.

Both classes subclass :class:`~bibliofabric.exceptions.NotFoundError`, so a
caller that catches the 404 error keeps working. The message is the text
the Archive sent.
"""

from bibliofabric.exceptions import NotFoundError


class ReleaseNotFoundError(NotFoundError):
    """The Archive holds no release under that identifier.

    The same paper can answer under another identifier: a DOI it never
    imported can still be known by PMID, so the caller may ask again.
    """


class NoFulltextError(NotFoundError):
    """The Archive knows the release and holds no archived copy of its file.

    Every identifier of the release would answer the same, so asking again
    cannot change the result.
    """


__all__ = ["NoFulltextError", "ReleaseNotFoundError"]
