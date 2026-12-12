"""Reader for the JSON envelopes of the E-utilities.

``esearch.fcgi`` answers ``{"header": ..., "esearchresult": {...}}`` and
``esummary.fcgi`` answers ``{"header": ..., "result": {"uids": [...],
"<uid>": {...}}}``. This module does no I/O, so it lives outside ``_async/``
and has no sync twin; both client variants import the same class.
"""

from typing import Any

from bibliofabric.exceptions import APIError, ConfigurationError
from bibliofabric.unwrap import require_list


def _esearch_result(body: Any) -> dict[str, Any]:
    """Return the ``esearchresult`` object of an esearch envelope."""
    if isinstance(body, dict):
        result = body.get("esearchresult")
        if isinstance(result, dict):
            return result
    return {}


def _summary_result(body: Any) -> dict[str, Any]:
    """Return the ``result`` object of an esummary envelope."""
    if isinstance(body, dict):
        result = body.get("result")
        if isinstance(result, dict):
            return result
    return {}


class PubmedUnwrapper:
    """Extracts results, totals, and metadata from E-utilities JSON.

    ``esearch.fcgi`` reports caller mistakes with HTTP 200 and an ``ERROR``
    key inside ``esearchresult``; reading results from such a body raises
    :class:`bibliofabric.exceptions.ConfigurationError` with that message.
    """

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the raw records of the envelope, in upstream order.

        esearch ids arrive as plain strings and map to one-key records so
        they validate into :class:`bibliofabric.pubmed.Uid`. esummary records
        are keyed by uid inside ``result`` and are returned in the order of
        the ``uids`` list. A JSON object with neither an ``esearchresult``
        nor a ``result`` member is a malformed answer and raises
        :class:`APIError` instead of reading as an empty page.
        """
        search = _esearch_result(body)
        if search:
            if "ERROR" in search:
                raise ConfigurationError(
                    f"E-utilities esearch failed: {search['ERROR']}"
                )
            ids = require_list(search, "PubMed esearch", "idlist")
            return [{"uid": str(uid)} for uid in ids]
        summary = _summary_result(body)
        if summary:
            uids = require_list(summary, "PubMed esummary", "uids")
            records = []
            for uid in uids:
                record = summary.get(str(uid))
                if isinstance(record, dict):
                    records.append(record)
            return records
        raise APIError(
            "Expected an E-utilities envelope with an esearchresult or a "
            f"result member, got {type(body).__name__}."
        )

    def item(self, body: Any) -> dict[str, Any]:
        """Return the single esummary record, or ``{}`` when there is none."""
        records = self.results(body)
        return records[0] if len(records) == 1 else {}

    def total(self, body: Any) -> int | None:
        """Return the esearch hit count, or ``None`` for other envelopes."""
        search = _esearch_result(body)
        if "ERROR" in search:
            raise ConfigurationError(f"E-utilities esearch failed: {search['ERROR']}")
        count = search.get("count")
        if isinstance(count, str) and count.isdigit():
            return int(count)
        return None

    def next_cursor(self, body: Any) -> str | None:
        """E-utilities page by ``retstart`` offset, so there is no cursor."""
        return None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return the esearch envelope minus the id list and its total."""
        search = _esearch_result(body)
        excluded = {"idlist", "count"}
        return {key: value for key, value in search.items() if key not in excluded}


__all__ = ["PubmedUnwrapper"]
