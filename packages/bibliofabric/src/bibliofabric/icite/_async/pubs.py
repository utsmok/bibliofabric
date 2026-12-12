"""Client for the iCite publications route."""

from collections.abc import Mapping, Sequence
from typing import Any

from bibliofabric import OnError, ValidationError, unsupported_operation
from bibliofabric.exceptions import ConfigurationError

from ..dialect import ICITE_PUBS_PATH
from ..models import Publication
from .resources import ICiteResource


class PubsResource(ICiteResource[Publication]):
    """Client for the ``/pubs`` route: PubMed records with iCite metrics.

    The route takes PubMed ids and nothing else. iCite has no search, no
    paging, and no filters; the list operations raise
    :class:`ConfigurationError` without a request. Fetch one record with
    :meth:`get`, or many at once with :meth:`batch_get_by_pmid`, which
    chunks the ids so no request line grows past the gateway limit.
    """

    path = ICITE_PUBS_PATH
    model = Publication
    batch_size = 300

    search = unsupported_operation(
        "search", use="batch_get_by_pmid() with a list of PubMed ids"
    )
    iterate = unsupported_operation(
        "iterate", use="batch_get_by_pmid() with a list of PubMed ids"
    )
    collect = unsupported_operation(
        "collect", use="batch_get_by_pmid() with a list of PubMed ids"
    )
    first = unsupported_operation("first", use="get() with one PubMed id")
    count = unsupported_operation("count")

    async def batch_get_by_pmid(
        self,
        pmids: Sequence[str | int],
        *,
        batch_size: int | None = None,
        concurrency: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> dict[str, Publication]:
        """Fetch publications for many PubMed ids in bounded chunks.

        Ids accept the bare number and the ``pubmed.ncbi.nlm.nih.gov`` URL
        form; duplicates collapse. The result is keyed by the bare PubMed
        id. iCite silently drops ids it does not know, so those keys are
        absent from the result. Each request carries at most 300 ids,
        because the gateway rejects longer request lines with 413.

        Raises:
            ValidationError: A record fails validation, unless
                ``on_error="skip"`` collects it into ``failures``.
        """
        if isinstance(pmids, str | int):
            raise ConfigurationError(
                "batch_get_by_pmid takes a sequence of PubMed ids, not a "
                "single value. Wrap the id in a list, or call get() for one id."
            )
        return await self.batch_get(
            [str(pmid) for pmid in pmids],
            field="pmid",
            batch_size=batch_size,
            concurrency=concurrency,
            on_error=on_error,
            failures=failures,
            params=params,
        )


__all__ = ["PubsResource"]
