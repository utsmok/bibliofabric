"""Async PubMed client; the single source of truth for the sync twin."""

import logging
from functools import cached_property
from typing import override

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.auth import NoAuth, QueryParameterAuth
from bibliofabric.config import resolve_settings
from bibliofabric.exceptions import ConfigurationError

from ..config import PubmedSettings
from ..dialect import EUTILS_BASE_URL
from ..unwrapper import PubmedUnwrapper
from .info import InfoResource
from .links import LinksResource
from .records import RecordsResource
from .search import IdsResource
from .summaries import SummariesResource

logger = logging.getLogger(__name__)


class PubmedClient(BaseApiClient):
    """Client for the NCBI E-utilities (``eutils.ncbi.nlm.nih.gov``), the
    programmatic interface of PubMed.

    The client answers JSON everywhere except ``efetch.fcgi``, whose
    PubmedArticleSet XML it parses into :class:`bibliofabric.pubmed.PubmedArticle`
    models. Without an API key the upstream allows 3 requests per second,
    which the default settings pace; with ``api_key`` the ceiling rises to
    10 per second and ``PUBMED_MAX_REQUESTS_PER_SECOND=10`` uses it.
    ``api_key`` rides every request as the ``api_key`` query parameter and
    is redacted from logs; ``tool`` and ``email`` ride as plain contact
    parameters, as NCBI asks every caller to send them.
    """

    def __init__(
        self,
        settings: PubmedSettings | None = None,
        *,
        base_url: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        api_key: str | None = None,
        tool: str | None = None,
        email: str | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            base_url: API base URL override (testing).
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
            api_key: NCBI API key; overrides ``PUBMED_API_KEY``.
            tool: Value of the ``tool`` contact parameter; overrides
                ``PUBMED_TOOL``.
            email: Value of the ``email`` contact parameter; overrides
                ``PUBMED_EMAIL``.
        """
        resolved = resolve_settings(
            settings, PubmedSettings, api_key=api_key, tool=tool, email=email
        )
        key = (
            resolved.api_key.get_secret_value().strip()
            if resolved.api_key is not None
            else ""
        )
        super().__init__(
            base_url=base_url or EUTILS_BASE_URL,
            settings=resolved,
            unwrapper=PubmedUnwrapper(),
            auth=(QueryParameterAuth("api_key", key) if key else NoAuth()),
            http_client=http_client,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _pubmed_settings(self) -> PubmedSettings:
        """The settings of this client, typed for the resource modules."""
        settings = self._settings
        if not isinstance(settings, PubmedSettings):
            raise ConfigurationError(
                "PubMed resources need PubmedSettings; build the client "
                "through PubmedClient."
            )
        return settings

    @property
    @override
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON representation."""
        return {"Accept": "application/json"}

    @cached_property
    def ids(self) -> IdsResource:
        """The ``esearch.fcgi`` resource: uid search, counts, and paging."""
        return IdsResource(self)

    @cached_property
    def summaries(self) -> SummariesResource:
        """The ``esummary.fcgi`` resource: document summaries."""
        return SummariesResource(self)

    @cached_property
    def records(self) -> RecordsResource:
        """The ``efetch.fcgi`` resource: full PubMed records (XML)."""
        return RecordsResource(self)

    @cached_property
    def links(self) -> LinksResource:
        """The ``elink.fcgi`` resource: cross-database links and provider URLs."""
        return LinksResource(self)

    @cached_property
    def info(self) -> InfoResource:
        """The ``einfo.fcgi`` resource: database metadata and field lists."""
        return InfoResource(self)


__all__ = ["PubmedClient"]
