"""Wanfang implementation of bibliofabric's ``ResponseUnwrapper`` protocol.

Every search answer is ``{"documents": [...], "num_found": N}`` (the live
API spells the total ``numFound``; both spellings are read). The detail
route answers the document itself, so nothing in the client calls
``item()``; it stays faithful to the search envelope.
"""

from typing import Any

from bibliofabric.exceptions import APIError


class WanfangUnwrapper:
    """Extracts records, totals, and metadata from Wanfang JSON."""

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the ``documents`` list of a search answer.

        Raises:
            APIError: The body is not a JSON object with a ``documents``
                list.
        """
        if not isinstance(body, dict):
            raise APIError(
                f"Wanfang answer is not a JSON object but {type(body).__name__}",
                body=body,
            )
        documents = body.get("documents")
        if not isinstance(documents, list):
            raise APIError("Wanfang answer has no documents list", body=body)
        return documents

    def item(self, body: Any) -> dict[str, Any]:
        """Return the first document of a search answer.

        Raises:
            APIError: The body has no ``documents`` list.
        """
        documents = self.results(body)
        return documents[0] if documents else {}

    def total(self, body: Any) -> int | None:
        """Return ``num_found`` (or the live ``numFound`` spelling)."""
        if not isinstance(body, dict):
            return None
        total = body.get("num_found", body.get("numFound"))
        return total if isinstance(total, int) else None

    def next_cursor(self, body: Any) -> str | None:
        """Return ``None``; Wanfang pages by offset, not by cursor."""
        del body
        return None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return the envelope without the documents.

        The live API writes query feedback into ``msg``; it rides here.
        """
        if not isinstance(body, dict):
            return {}
        return {key: value for key, value in body.items() if key != "documents"}


__all__ = ["WanfangUnwrapper"]
