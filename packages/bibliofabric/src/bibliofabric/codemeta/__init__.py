"""bibliofabric.codemeta: parsers for CodeMeta JSON-LD and CFF citation files.

Pure parsers for the two software citation metadata files a repository
carries, with no HTTP client behind them: ``codemeta.json``
(https://codemeta.github.io) and ``CITATION.cff``
(https://citation-file-format.github.io).
"""

from .models import (
    AGENT_TYPES,
    RECORD_TYPES,
    CffActor,
    CffEntity,
    CffIdentifier,
    CffPerson,
    CffRecord,
    CffReference,
    CodemetaAgent,
    CodemetaCreativeWork,
    CodemetaRecord,
)
from .parse import parse_cff, parse_cff_file, parse_codemeta, parse_codemeta_file

__all__ = [
    "AGENT_TYPES",
    "CffActor",
    "CffEntity",
    "CffIdentifier",
    "CffPerson",
    "CffRecord",
    "CffReference",
    "RECORD_TYPES",
    "CodemetaAgent",
    "CodemetaCreativeWork",
    "CodemetaRecord",
    "parse_codemeta",
    "parse_codemeta_file",
    "parse_cff",
    "parse_cff_file",
]
