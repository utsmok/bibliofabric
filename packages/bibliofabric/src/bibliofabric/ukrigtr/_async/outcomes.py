"""Clients for outcome search: the merged route and the per-type routes."""

from typing import Self
from urllib.parse import quote

from bibliofabric import BaseApiClient
from bibliofabric.exceptions import ConfigurationError

from ..models.outcome import (
    ArtisticAndCreativeProduct,
    Collaboration,
    Dissemination,
    Exploitation,
    FurtherFunding,
    ImpactSummary,
    IntellectualProperty,
    KeyFinding,
    Outcome,
    PolicyInfluence,
    Product,
    Publication,
    ResearchDatabaseAndModel,
    ResearchMaterial,
    SoftwareAndTechnicalProduct,
    SpinOut,
)
from ..unwrapper import GtrOutcomesUnwrapper
from .resources import UKRIGTR_DIALECT, UkriGtrResource

_OUTCOMES_UNWRAPPER = GtrOutcomesUnwrapper()


class OutcomeTypeResource[E: Outcome](UkriGtrResource[E]):
    """Typed client for one ``/outcomes/{type}`` route.

    ``for_project(project_id)`` returns the same client bound to the
    project-scoped route (``/projects/{id}/outcomes/{type}``).
    """

    dialect = UKRIGTR_DIALECT

    def __init__(self, client: BaseApiClient, *, segment: str, model: type[E]) -> None:
        super().__init__(client)
        self.path = f"outcomes/{segment}"
        self.model = model
        self._segment = segment

    @property
    def _unwrapper(self) -> GtrOutcomesUnwrapper:
        """Per-type envelopes speak the multi-type outcomes envelope."""
        return _OUTCOMES_UNWRAPPER

    def for_project(self, project_id: str) -> Self:
        """Return this client bound to one project's outcomes of this type."""
        scoped = type(self)(self._client, segment=self._segment, model=self.model)
        scoped.path = (
            f"projects/{quote(str(project_id), safe='')}/outcomes/{self._segment}"
        )
        return scoped


class OutcomesResource(UkriGtrResource[Outcome]):
    """Client for the merged ``/outcomes`` route and the per-type routes.

    The merged route pages one global stream grouped by outcome type in
    alphabetical order; each typed attribute (``key_findings``,
    ``publications``, ...) offers ``search``, ``iterate``, ``count``, ``get``,
    and ``exists`` against that type's own route. The
    ``other_research_items`` type has no upstream route.
    """

    path = "outcomes"
    model = Outcome
    dialect = UKRIGTR_DIALECT

    @property
    def _unwrapper(self) -> GtrOutcomesUnwrapper:
        """The merged envelope carries one list per outcome type."""
        return _OUTCOMES_UNWRAPPER

    @property
    def key_findings(self) -> OutcomeTypeResource[KeyFinding]:
        """``/outcomes/keyfindings``: key finding outcomes."""
        return OutcomeTypeResource(
            self._client, segment="keyfindings", model=KeyFinding
        )

    @property
    def impact_summaries(self) -> OutcomeTypeResource[ImpactSummary]:
        """``/outcomes/impactsummaries``: impact summary outcomes."""
        return OutcomeTypeResource(
            self._client, segment="impactsummaries", model=ImpactSummary
        )

    @property
    def publications(self) -> OutcomeTypeResource[Publication]:
        """``/outcomes/publications``: publication outcomes."""
        return OutcomeTypeResource(
            self._client, segment="publications", model=Publication
        )

    @property
    def collaborations(self) -> OutcomeTypeResource[Collaboration]:
        """``/outcomes/collaborations``: collaboration outcomes."""
        return OutcomeTypeResource(
            self._client, segment="collaborations", model=Collaboration
        )

    @property
    def intellectual_properties(self) -> OutcomeTypeResource[IntellectualProperty]:
        """``/outcomes/intellectualproperties``: intellectual property outcomes."""
        return OutcomeTypeResource(
            self._client, segment="intellectualproperties", model=IntellectualProperty
        )

    @property
    def policy_influences(self) -> OutcomeTypeResource[PolicyInfluence]:
        """``/outcomes/policyinfluences``: policy influence outcomes."""
        return OutcomeTypeResource(
            self._client, segment="policyinfluences", model=PolicyInfluence
        )

    @property
    def products(self) -> OutcomeTypeResource[Product]:
        """``/outcomes/products``: product intervention outcomes."""
        return OutcomeTypeResource(self._client, segment="products", model=Product)

    @property
    def research_materials(self) -> OutcomeTypeResource[ResearchMaterial]:
        """``/outcomes/researchmaterials``: research material outcomes."""
        return OutcomeTypeResource(
            self._client, segment="researchmaterials", model=ResearchMaterial
        )

    @property
    def spin_outs(self) -> OutcomeTypeResource[SpinOut]:
        """``/outcomes/spinouts``: spin out outcomes."""
        return OutcomeTypeResource(self._client, segment="spinouts", model=SpinOut)

    @property
    def further_fundings(self) -> OutcomeTypeResource[FurtherFunding]:
        """``/outcomes/furtherfundings``: further funding outcomes."""
        return OutcomeTypeResource(
            self._client, segment="furtherfundings", model=FurtherFunding
        )

    @property
    def disseminations(self) -> OutcomeTypeResource[Dissemination]:
        """``/outcomes/disseminations``: dissemination outcomes."""
        return OutcomeTypeResource(
            self._client, segment="disseminations", model=Dissemination
        )

    @property
    def artistic_products(self) -> OutcomeTypeResource[ArtisticAndCreativeProduct]:
        """``/outcomes/artisticandcreativeproducts``: artistic product outcomes."""
        return OutcomeTypeResource(
            self._client,
            segment="artisticandcreativeproducts",
            model=ArtisticAndCreativeProduct,
        )

    @property
    def software_products(self) -> OutcomeTypeResource[SoftwareAndTechnicalProduct]:
        """``/outcomes/softwareandtechnicalproducts``: software product outcomes."""
        return OutcomeTypeResource(
            self._client,
            segment="softwareandtechnicalproducts",
            model=SoftwareAndTechnicalProduct,
        )

    @property
    def research_databases(self) -> OutcomeTypeResource[ResearchDatabaseAndModel]:
        """Upstream serves no route for this type; accessing it raises.

        The records still appear in the merged ``/outcomes`` stream.
        """
        raise ConfigurationError(
            "upstream serves no /outcomes/researchdatabasesandmodels route; "
            "the records appear only in the merged /outcomes stream"
        )

    @property
    def exploitations(self) -> OutcomeTypeResource[Exploitation]:
        """Upstream serves no route for this type; accessing it raises.

        The records still appear in the merged ``/outcomes`` stream.
        """
        raise ConfigurationError(
            "upstream serves no /outcomes/exploitations route; the records "
            "appear only in the merged /outcomes stream"
        )

    @property
    def other_research_items(self) -> OutcomeTypeResource[Outcome]:
        """Upstream serves no route for this type; accessing it raises.

        The records still appear in the merged ``/outcomes`` stream.
        """
        raise ConfigurationError(
            "upstream serves no /outcomes/otherresearchitems route; the "
            "records appear only in the merged /outcomes stream"
        )


__all__ = ["OutcomeTypeResource", "OutcomesResource"]
