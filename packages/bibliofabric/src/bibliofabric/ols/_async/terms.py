"""Client for the OLS4 term route under ``/api/ontologies/{ontology}/terms``."""

from typing import TYPE_CHECKING
from urllib.parse import quote

from bibliofabric import ConfigurationError, attached_request, validate_model

from ..models import OlsTerm

if TYPE_CHECKING:
    from .client import OlsClient


class TermsResource:
    """Reads single ontology terms by IRI.

    A plain class holding the client, like Wikidata's SPARQL resource:
    the route answers one record per call, so the framework paging
    machinery does not apply.
    """

    def __init__(self, client: "OlsClient") -> None:
        """Build the resource on the main client."""
        self._client = client

    async def get(self, ontology: str, iri: str) -> OlsTerm:
        """Return one term of ``ontology`` by IRI.

        Args:
            ontology: The ontology id (``efo``, ``hp``, ``mondo``, ...).
            iri: The full IRI of the term
                (``http://www.ebi.ac.uk/efo/EFO_1001503``). The IRI is
                percent-encoded twice because the Tomcat front end decodes
                one level before the OLS4 router resolves the path.

        Returns:
            The term with ``label``, ``description``, ``synonyms``, and
            every extra field the route answers.
        """
        if "://" not in iri:
            raise ConfigurationError(
                f"iri must be a full IRI (e.g. 'http://www.ebi.ac.uk/efo/"
                f"EFO_0000400'), got {iri!r}."
            )
        # The Tomcat front end decodes one level; the OLS4 router needs the
        # IRI still encoded, so the client sends it double-encoded.
        encoded_iri = quote(quote(iri, safe=""), safe="")
        path = f"api/ontologies/{quote(ontology, safe='')}/terms/{encoded_iri}"
        response = await self._client.request("GET", path)
        body = self._client._parse_body(response)
        return validate_model(
            OlsTerm, body, request=attached_request(response), response=response
        )


__all__ = ["TermsResource"]
