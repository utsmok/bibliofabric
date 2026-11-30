"""Clients for the GLEIF metadata and reference data routes.

All routes answer JSON:API lists with ``page[number]``/``page[size]`` and
a detail route by id, which the framework base covers through ``search()``
and ``get()``. Only the accredited jurisdictions of an LEI issuer need a
custom walk.
"""

from ..models import (
    Country,
    DataField,
    EntityLegalForm,
    Jurisdiction,
    LeiIssuer,
    LeiIssuerJurisdiction,
    OfficialOrganizationalRole,
    Region,
    RegistrationAgent,
    RegistrationAuthority,
    VleiIssuer,
)
from .resources import GleifResource


class FieldsResource(GleifResource[DataField]):
    """Client for the ``/fields`` endpoint: LEI data field metadata."""

    path = "fields"
    model = DataField


class LeiIssuersResource(GleifResource[LeiIssuer]):
    """Client for the ``/lei-issuers`` endpoint."""

    path = "lei-issuers"
    model = LeiIssuer

    async def jurisdictions(
        self, issuer_id: str, *, limit: int | None = None
    ) -> list[LeiIssuerJurisdiction]:
        """Return the jurisdictions an issuer is accredited for."""
        return await self._collect_path(
            f"{self.path}/{self._normalize_id(issuer_id)}/jurisdictions",
            LeiIssuerJurisdiction,
            limit=limit,
        )


class VleiIssuersResource(GleifResource[VleiIssuer]):
    """Client for the ``/vlei-issuers`` endpoint."""

    path = "vlei-issuers"
    model = VleiIssuer


class CountriesResource(GleifResource[Country]):
    """Client for the ``/countries`` endpoint."""

    path = "countries"
    model = Country


class RegionsResource(GleifResource[Region]):
    """Client for the ``/regions`` endpoint: ISO 3166 subdivisions."""

    path = "regions"
    model = Region


class JurisdictionsResource(GleifResource[Jurisdiction]):
    """Client for the ``/jurisdictions`` endpoint."""

    path = "jurisdictions"
    model = Jurisdiction


class EntityLegalFormsResource(GleifResource[EntityLegalForm]):
    """Client for the ``/entity-legal-forms`` endpoint."""

    path = "entity-legal-forms"
    model = EntityLegalForm


class OfficialOrganizationalRolesResource(GleifResource[OfficialOrganizationalRole]):
    """Client for the ``/official-organizational-roles`` endpoint."""

    path = "official-organizational-roles"
    model = OfficialOrganizationalRole


class RegistrationAuthoritiesResource(GleifResource[RegistrationAuthority]):
    """Client for the ``/registration-authorities`` endpoint."""

    path = "registration-authorities"
    model = RegistrationAuthority


class RegistrationAgentsResource(GleifResource[RegistrationAgent]):
    """Client for the ``/registration-agents`` endpoint."""

    path = "registration-agents"
    model = RegistrationAgent


__all__ = [
    "CountriesResource",
    "EntityLegalFormsResource",
    "FieldsResource",
    "JurisdictionsResource",
    "LeiIssuersResource",
    "OfficialOrganizationalRolesResource",
    "RegionsResource",
    "RegistrationAgentsResource",
    "RegistrationAuthoritiesResource",
    "VleiIssuersResource",
]
