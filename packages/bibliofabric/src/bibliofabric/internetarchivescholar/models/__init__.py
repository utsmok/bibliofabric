"""Models of the Internet Archive Scholar client."""

from .container import Container
from .creator import Creator
from .file import CAPTURE_RELS, File, FileUrl
from .fulltext import FulltextCapture
from .release import (
    Release,
    ReleaseAbstract,
    ReleaseCitation,
    ReleaseContrib,
    ReleaseExtid,
    ReleaseRef,
)
from .work import Work

__all__ = [
    "CAPTURE_RELS",
    "Container",
    "Creator",
    "File",
    "FileUrl",
    "FulltextCapture",
    "Release",
    "ReleaseAbstract",
    "ReleaseCitation",
    "ReleaseContrib",
    "ReleaseExtid",
    "ReleaseRef",
    "Work",
]
