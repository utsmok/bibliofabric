"""bibliofabric.signposting: resolver for FAIR signposting typed links."""

from ._async.client import SignpostingClient
from ._sync.client import SignpostingSyncClient
from .config import SignpostingSettings
from .dialect import DOI_BASE_URL, LINKSET_JSON, LINKSET_TEXT, normalize_doi
from .linkparse import link_urls, linkset_from_links, parse_links
from .models import (
    SignpostingLink,
    SignpostingLinkset,
    SignpostingLinksetGroup,
    SignpostingResult,
)

__all__ = [
    "DOI_BASE_URL",
    "LINKSET_JSON",
    "LINKSET_TEXT",
    "SignpostingClient",
    "SignpostingLink",
    "SignpostingLinkset",
    "SignpostingLinksetGroup",
    "SignpostingResult",
    "SignpostingSettings",
    "SignpostingSyncClient",
    "link_urls",
    "linkset_from_links",
    "normalize_doi",
    "parse_links",
]
