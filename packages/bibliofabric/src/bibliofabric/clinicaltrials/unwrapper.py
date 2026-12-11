"""ClinicalTrials.gov implementation of bibliofabric's ``ResponseUnwrapper`` protocol.

Search answers look like ``{"studies": [...], "nextPageToken": "...",
"totalCount": ...}``; ``nextPageToken`` disappears on the last page and
``totalCount`` appears only when the request carried ``countTotal=true``.
Single-study answers are the study object itself, unwrapped.
"""

from typing import Any

from bibliofabric.exceptions import APIError


class ClinicalTrialsUnwrapper:
    """Extracts studies, totals, and page tokens from ClinicalTrials.gov JSON."""

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the list of study records in a search answer.

        Raises ``APIError`` when the body is not the expected envelope: a
        dropped answer would silently shrink the search to zero studies.
        """
        if not isinstance(body, dict) or not isinstance(body.get("studies"), list):
            raise APIError(
                "Expected a search envelope with a studies list from "
                f"ClinicalTrials.gov, got {type(body).__name__}."
            )
        return list(body["studies"])

    def item(self, body: Any) -> dict[str, Any]:
        """Return the record itself; single-study routes are unwrapped."""
        return body

    def total(self, body: Any) -> int | None:
        """Return ``totalCount``, or ``None`` when the request opted out."""
        if not isinstance(body, dict):
            return None
        total = body.get("totalCount")
        return None if total is None else int(total)

    def next_cursor(self, body: Any) -> str | None:
        """Return ``nextPageToken``, or ``None`` on the last page."""
        if not isinstance(body, dict):
            return None
        token = body.get("nextPageToken")
        return None if token is None else str(token)

    def meta(self, body: Any) -> dict[str, Any]:
        """Return the envelope keys the page object does not already carry."""
        if not isinstance(body, dict):
            return {}
        return {
            key: value
            for key, value in body.items()
            if key not in ("studies", "nextPageToken", "totalCount")
        }


__all__ = ["ClinicalTrialsUnwrapper"]
