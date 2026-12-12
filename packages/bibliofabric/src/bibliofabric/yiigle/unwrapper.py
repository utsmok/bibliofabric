"""Yiigle implementation of bibliofabric's ``ResponseUnwrapper`` protocol.

Every Yiigle JSON answer is ``{"code": 200, "message": "操作成功", "data":
{"result": {"searchTotal": N, "infos": [...], "aggregations": {...}}}}``.
An empty ``infos`` list is a real empty result; a non-200 ``code`` raises
:class:`APIError` with the message.
"""

from typing import Any

from bibliofabric.exceptions import APIError


class YiigleUnwrapper:
    """Extracts records, totals, and metadata from Yiigle JSON."""

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the ``data.result.infos`` list of an answer.

        Raises:
            APIError: The ``code`` is not 200, or the result carries no
                ``infos`` list.
        """
        result = self._result(body)
        infos = result.get("infos")
        if not isinstance(infos, list):
            raise APIError("Yiigle answer has no infos list", body=result)
        return infos

    def item(self, body: Any) -> dict[str, Any]:
        """Return the first record.

        Yiigle has no single-record route, so nothing in the client calls
        this; it stays faithful to the envelope should a caller use it.

        Raises:
            APIError: The body has no ``infos`` list.
        """
        infos = self.results(body)
        return infos[0] if infos else {}

    def total(self, body: Any) -> int | None:
        """Return ``data.result.searchTotal``."""
        total = self._result(body).get("searchTotal")
        return total if isinstance(total, int) else None

    def next_cursor(self, body: Any) -> str | None:
        """Return ``None``; Yiigle pages by page number, not by cursor."""
        del body
        return None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return the result object without the records."""
        result = self._result(body)
        return {key: value for key, value in result.items() if key != "infos"}

    def _result(self, body: Any) -> dict[str, Any]:
        """Return the ``data.result`` object of an answer.

        Raises:
            APIError: The body is not a JSON object, the ``code`` is not
                200, or ``data.result`` is missing.
        """
        if not isinstance(body, dict):
            raise APIError(
                f"Yiigle answer is not a JSON object but {type(body).__name__}",
                body=body,
            )
        if body.get("code") not in (None, 0, 200):
            raise APIError(
                f"Yiigle answered code {body.get('code')}: {body.get('message')}",
                body=body,
            )
        data = body.get("data")
        if not isinstance(data, dict):
            raise APIError("Yiigle answer has no data object", body=body)
        result = data.get("result")
        if not isinstance(result, dict):
            raise APIError("Yiigle answer has no result object", body=data)
        return result


__all__ = ["YiigleUnwrapper"]
