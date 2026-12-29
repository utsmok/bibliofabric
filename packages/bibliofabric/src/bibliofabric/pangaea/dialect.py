"""Constants of the PANGAEA hosts, the search dialect, and the citation formats.

``SEARCH_DIALECT`` tells bibliofabric how the search index of
``PANGAEA_SEARCH_URL`` reads a request body. The resources that consume
these constants live in :mod:`bibliofabric.pangaea._async.resources` (their
sync twins are generated from them).
"""

from typing import Literal

from bibliofabric.paging import QueryDialect

#: Base URL of the DOI landing routes: metadata, citations, and data downloads.
PANGAEA_API_BASE_URL = "https://doi.pangaea.de"

#: The search index (an Elasticsearch instance over the dataset metadata,
#: scheme ``panmd``); search requests are POSTed here as JSON.
PANGAEA_SEARCH_URL = "https://ws.pangaea.de/es/pangaea/panmd/_search"

#: The OAI-PMH 2.0 provider.
PANGAEA_OAI_ENDPOINT = "https://ws.pangaea.de/oai/provider"

#: ``Accept`` header that makes the DOI landing answer schema.org JSON-LD.
JSONLD_ACCEPT = "application/ld+json"

#: Largest ``size`` one search request asks for. The index accepted 1000
#: hits on 2026-12-29; the window below is the index's own limit.
PANGAEA_SEARCH_MAX_PAGE_SIZE = 1000

#: The index answers ``from + size`` up to this number; above it the answer
#: is HTTP 500 ``Result window is too large`` (measured 2026-12-29).
PANGAEA_SEARCH_WINDOW = 10_000

SEARCH_DIALECT = QueryDialect(
    page_size_param="size",
    max_page_size=PANGAEA_SEARCH_MAX_PAGE_SIZE,
    default_page_size=25,
    iterate_page_size=100,
    count_page_size=0,
    page_param=None,
    offset_param="from",
    page_start=1,
    window_cap=PANGAEA_SEARCH_WINDOW,
    sort_param=None,
    query_param="q",
    select_param=None,
)
"""The search index pages by ``from`` and ``size`` and takes a Lucene
``query_string`` as ``q`` (the body hook nests both). It has no sort
parameter, because a sort is a JSON structure of the body."""

#: The DOI landing pages not at all: one request is one dataset.
DATASET_DIALECT = QueryDialect(
    page_size_param=None,
    sort_param=None,
    query_param=None,
    select_param=None,
)

CitationFormat = Literal["text", "bibtex", "ris"]
"""Citation styles the DOI landing serves: a plain text line, BibTeX, RIS."""

#: ``format`` parameter of each citation style.
CITATION_FORMATS = {
    "text": "citation_text",
    "bibtex": "citation_bibtex",
    "ris": "citation_ris",
}

#: ``Accept`` header of each citation style, as the landing's ``Link``
#: header advertises them.
CITATION_ACCEPT = {
    "text": "text/x-bibliography",
    "bibtex": "application/x-bibtex",
    "ris": "application/x-research-info-systems",
}

__all__ = [
    "CITATION_ACCEPT",
    "CITATION_FORMATS",
    "CitationFormat",
    "DATASET_DIALECT",
    "JSONLD_ACCEPT",
    "PANGAEA_API_BASE_URL",
    "PANGAEA_OAI_ENDPOINT",
    "PANGAEA_SEARCH_MAX_PAGE_SIZE",
    "PANGAEA_SEARCH_URL",
    "PANGAEA_SEARCH_WINDOW",
    "SEARCH_DIALECT",
]
