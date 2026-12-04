"""Clients for outcome search: the merged route and the per-type routes."""

from collections.abc import AsyncIterator, Mapping, Sequence
from typing import Any, Self
from urllib.parse import quote

from pydantic import BaseModel

from bibliofabric import (
    BaseApiClient,
    OnError,
    ValidationError,
    unsupported_operation,
)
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

    get = unsupported_operation(
        "get", use="a typed outcome resource such as client.outcomes.publications.get()"
    )
    exists = unsupported_operation(
        "exists",
        use="a typed outcome resource such as client.outcomes.publications.exists()",
    )

    @property
    def _unwrapper(self) -> GtrOutcomesUnwrapper:
        """The merged envelope carries one list per outcome type."""
        return _OUTCOMES_UNWRAPPER

    def iterate(self, *args: Any, **kwargs: Any) -> AsyncIterator[Outcome]:
        """Unavailable on the merged route: upstream repeats records across pages.

        Neighboring pages of the merged stream share most of their records
        (9 of 10 ids in an observed page 1 and 2 pair), so iterating it would
        yield mostly duplicates. The typed routes page cleanly; iterate one of
        those instead, for example ``client.outcomes.publications.iterate()``.
        """
        raise ConfigurationError(
            "OutcomesResource.iterate() is unavailable: the merged /outcomes "
            "route repeats records across pages upstream. Iterate a typed "
            "route such as client.outcomes.publications.iterate() instead."
        )

    async def first(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page_size: int | None = 1,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Outcome | None:
        """Return the first merged outcome, or ``None`` when there is none.

        Reads one page of ``search()`` directly because ``collect()`` routes
        through the disabled merged ``iterate()``. A page size under the
        API floor of 10 clamps up to it through the dialect's
        ``min_page_size``.
        """
        page = await self.search(
            filters,
            query=query,
            sort=sort,
            select=select,
            page_size=page_size,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            params=params,
        )
        return page.results[0] if page.results else None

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
