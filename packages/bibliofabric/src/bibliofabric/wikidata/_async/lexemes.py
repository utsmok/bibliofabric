"""Client for the WikibaseLexeme REST API.

The lexeme routes live under ``/w/rest.php/wikibaselexeme/v0`` (the same
routes under ``wikibase/v1`` answer 404, verified 2026-11-27). Only the
lexeme entity route exists; per-form and per-sense routes answer
``rest-no-match``, so forms and senses come inside the lexeme payload.
"""

from bibliofabric import BaseApiClient, attached_request, validate_model
from bibliofabric.exceptions import ConfigurationError

from ..dialect import REST_LEXEME_PREFIX
from ..ids import normalize_wikidata_id
from ..models import RestLexeme


class LexemesResource:
    """Client for the REST lexeme routes."""

    def __init__(self, client: BaseApiClient) -> None:
        """Build the resource client on a ``WikidataClient``."""
        self._client = client

    async def get(self, id: str) -> RestLexeme:
        """Return the full REST lexeme for ``id`` (lemmas, forms, senses).

        Only ``L`` ids serve the lexeme route, so any other id raises
        ``ConfigurationError`` before a request is sent.
        """
        normalized = normalize_wikidata_id(id)
        if normalized[0] != "L":
            raise ConfigurationError(f"Expected a lexeme id such as 'L2', got {id!r}.")
        response = await self._client.request(
            "GET", f"{REST_LEXEME_PREFIX}/entities/lexemes/{normalized}"
        )
        return validate_model(
            RestLexeme,
            self._client._parse_body(response),
            request=attached_request(response),
            response=response,
        )


__all__ = ["LexemesResource"]
