"""The OSF Preprints conformance battery and targeted probes.

The battery runs on the ``/v2/preprints/`` list route, the route a harvest
uses. The API reports errors by HTTP status (unknown filters and missing
records answer 4xx), so the battery uses HTTP_STATUS.
"""

from collections.abc import Mapping

from bibliofabric.osfpreprints import (
    OsfCitation,
    OsfPreprint,
    OsfPreprintProvider,
    OsfPreprintsClient,
    OsfPreprintsSettings,
    PreprintFilters,
    ProviderFilters,
)
from bibliofabric.paging import Page
from bibliofabric_monitor.classify import ClientOutcome
from bibliofabric_monitor.spec import (
    ApiBattery,
    BatteryCase,
    ClientObservation,
    ErrorConvention,
    Observation,
    Probe,
    ProbeContext,
    Req,
    TargetedProbe,
)
from bibliofabric_monitor.transport import RecordedResponse

BASE_URL = "https://api.osf.io/v2"
PREPRINTS = f"{BASE_URL}/preprints/"
PROVIDERS = f"{BASE_URL}/preprint_providers/"
DOC_PROVIDERS = f"{BASE_URL}/providers/preprints/"

#: The list routes cap page[size] at 100; the provider list serves 1000.
DOCUMENTED_PER_PAGE_MAX = 100

#: Preprint id that does not exist (checked live).
MISSING_PREPRINT_ID = "nonexistent-id-g3"

#: Ordinary-success status for descriptive checks.
HTTP_OK = 200
#: Client-error and server-error status bounds for the rejection check.
_CLIENT_ERROR_MIN = 400
_SERVER_ERROR_MIN = 500

#: The extra attributes only the legacy provider alias serves.
LEGACY_ONLY_FIELDS = (
    "banner_path",
    "email_contact",
    "header_text",
    "logo_path",
    "social_facebook",
    "social_instagram",
    "social_twitter",
    "subjects_acceptable",
)


def _data(response: RecordedResponse) -> list[dict]:
    body = response.json()
    value = body.get("data") if isinstance(body, dict) else None
    return (
        [item for item in value if isinstance(item, dict)]
        if isinstance(value, list)
        else []
    )


def _links(response: RecordedResponse) -> dict:
    body = response.json()
    links = body.get("links") if isinstance(body, dict) else None
    return links if isinstance(links, dict) else {}


def _total(response: RecordedResponse) -> int | None:
    meta = _links(response).get("meta")
    value = meta.get("total") if isinstance(meta, dict) else None
    if isinstance(value, int):
        return value
    return len(_data(response))


def _count(response: RecordedResponse) -> int | None:
    return _total(response)


def _ids(response: RecordedResponse) -> list[str]:
    return [str(item.get("id")) for item in _data(response) if item.get("id")]


def _native_error(response: RecordedResponse) -> None:
    """OSF Preprints reports errors by status, not in a 200 body."""
    return


def _echoed_page_size(response: RecordedResponse) -> int | None:
    meta = _links(response).get("meta")
    value = meta.get("per_page") if isinstance(meta, dict) else None
    return value if isinstance(value, int) else None


def _has_next_link(response: RecordedResponse) -> bool:
    return bool(_links(response).get("next"))


def _client(credentials: Mapping[str, str]) -> OsfPreprintsClient:
    """Build an OsfPreprintsClient forwarding ``OSFPREPRINTS_API_KEY`` when present."""
    return OsfPreprintsClient(
        OsfPreprintsSettings(_env_file=None),
        api_key=credentials.get("OSFPREPRINTS_API_KEY") or None,
    )


async def _preprint_page(note: str, page: Page[OsfPreprint]) -> ClientObservation:
    ids = [str(record.id) for record in page.results]
    total = page.total
    return ClientObservation(
        count=total if isinstance(total, int) else len(ids),
        returned_count=len(page.results),
        ids=ids,
        note=note,
    )


async def _p3_client(context: ProbeContext) -> ClientObservation:
    """The client clamps page_size to the dialect's 100 before sending."""
    async with _client(context.credentials) as client:
        page = await client.preprints.search(page_size=1000)
    return await _preprint_page("preprints.search(page_size=1000)", page)


async def _p5_client(context: ProbeContext) -> ClientObservation:
    """The client maps the 404 of a missing preprint to NotFoundError."""
    async with _client(context.credentials) as client:
        record = await client.preprints.get(MISSING_PREPRINT_ID)
    return ClientObservation(
        count=1, ids=[str(record.id)], note="preprints.get(missing)"
    )


async def _window_shift_raw(context: ProbeContext) -> Observation:
    """Bare probe of the shifting list window across four pages (osfpreprints-03)."""
    seen: set[str] = set()
    statuses: list[int] = []
    for page_number in range(1, 5):
        outcome = await context.client.send(
            "osfpreprints.window-shift.raw",
            Req(
                url=PREPRINTS,
                params={"page[size]": "100", "page": str(page_number)},
            ),
        )
        statuses.append(outcome.response.status_code if outcome.response else 0)
        if outcome.response is not None and outcome.response.status_code == HTTP_OK:
            seen.update(_ids(outcome.response))
    if any(status != HTTP_OK for status in statuses):
        return Observation(reproduced=None, details={"statuses": statuses})
    reproduced = len(seen) < 4 * 100
    return Observation(
        reproduced=reproduced,
        details={"count": len(seen), "pages_requested": 4 * 100},
    )


async def _q_ignored_raw(context: ProbeContext) -> Observation:
    """Bare probe of the silently ignored q parameter (osfpreprints-05)."""
    plain = await context.client.send(
        "osfpreprints.q-ignored.plain", Req(url=PREPRINTS, params={"page[size]": "5"})
    )
    queried = await context.client.send(
        "osfpreprints.q-ignored.queried",
        Req(url=PREPRINTS, params={"page[size]": "5", "q": "craniofacial"}),
    )
    if plain.response is None or queried.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    if plain.response.status_code != HTTP_OK or queried.response.status_code != HTTP_OK:
        return Observation(
            reproduced=None,
            details={
                "status_plain": plain.response.status_code,
                "status_queried": queried.response.status_code,
            },
        )
    reproduced = _ids(plain.response) == _ids(queried.response) and _total(
        plain.response
    ) == _total(queried.response)
    return Observation(
        reproduced=reproduced,
        details={"count": _total(queried.response), "identical": reproduced},
    )


async def _invalid_date_raw(context: ProbeContext) -> Observation:
    """Bare probe of the silently ignored unparseable date (osfpreprints-07)."""
    invalid = await context.client.send(
        "osfpreprints.invalid-date-ignored.invalid",
        Req(
            url=PREPRINTS,
            params={"page[size]": "1", "filter[date_created][gte]": "notadate"},
        ),
    )
    unfiltered = await context.client.send(
        "osfpreprints.invalid-date-ignored.unfiltered",
        Req(url=PREPRINTS, params={"page[size]": "1"}),
    )
    valid = await context.client.send(
        "osfpreprints.invalid-date-ignored.valid",
        Req(
            url=PREPRINTS,
            params={"page[size]": "1", "filter[date_created][gte]": "2025-01-01"},
        ),
    )
    if (
        invalid.response is None
        or unfiltered.response is None
        or valid.response is None
    ):
        return Observation(reproduced=None, details={"problem": "transport_error"})
    statuses = [
        invalid.response.status_code,
        unfiltered.response.status_code,
        valid.response.status_code,
    ]
    if _CLIENT_ERROR_MIN <= statuses[0] < _SERVER_ERROR_MIN:
        # The upstream now rejects the unparseable date with HTTP 400; the
        # silently-ignored behavior is gone.
        return Observation(reproduced=False, details={"statuses": statuses})
    if any(status != HTTP_OK for status in statuses):
        return Observation(reproduced=None, details={"statuses": statuses})
    total_invalid = _total(invalid.response)
    total_unfiltered = _total(unfiltered.response)
    total_valid = _total(valid.response)
    if total_invalid is None or total_unfiltered is None or total_valid is None:
        return Observation(
            reproduced=None,
            details={
                "total_invalid": total_invalid,
                "total_unfiltered": total_unfiltered,
                "total_valid": total_valid,
            },
        )
    reproduced = total_invalid == total_unfiltered and total_valid < total_unfiltered
    return Observation(
        reproduced=reproduced,
        details={
            "count": total_invalid,
            "total_unfiltered": total_unfiltered,
            "total_valid": total_valid,
        },
    )


async def _invalid_date_client(context: ProbeContext) -> ClientObservation:
    """The client sends the unparseable value as given, like the bare call."""
    async with _client(context.credentials) as client:
        page = await client.preprints.search(
            filters=PreprintFilters(date_created_gte="notadate"), page_size=1
        )
    return await _preprint_page("preprints.search(date_created_gte=notadate)", page)


async def _provider_name_raw(context: ProbeContext) -> Observation:
    """Bare probe of the exact-match provider name filter (osfpreprints-09)."""
    osf = await context.client.send(
        "osfpreprints.provider-name-exact.osf",
        Req(url=PROVIDERS, params={"page[size]": "5", "filter[name]": "osf"}),
    )
    full = await context.client.send(
        "osfpreprints.provider-name-exact.full",
        Req(
            url=PROVIDERS,
            params={"page[size]": "5", "filter[name]": "Open Science Framework"},
        ),
    )
    if osf.response is None or full.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    if osf.response.status_code != HTTP_OK or full.response.status_code != HTTP_OK:
        return Observation(
            reproduced=None,
            details={
                "status_osf": osf.response.status_code,
                "status_full": full.response.status_code,
            },
        )
    total_osf = _total(osf.response)
    total_full = _total(full.response)
    if total_osf is None or total_full is None:
        return Observation(
            reproduced=None,
            details={"total_osf": total_osf, "total_full": total_full},
        )
    reproduced = total_osf == 0 and total_full >= 1
    return Observation(
        reproduced=reproduced,
        details={"count": total_osf, "total_full_name": total_full},
    )


async def _provider_name_client(context: ProbeContext) -> ClientObservation:
    """The client sends the same exact-match filter upstream."""
    async with _client(context.credentials) as client:
        page: Page[OsfPreprintProvider] = await client.providers.search(
            filters=ProviderFilters(name="osf")
        )
    ids = [str(record.id) for record in page.results]
    total = page.total
    return ClientObservation(
        count=total if isinstance(total, int) else len(ids),
        ids=ids,
        note="providers.search(filter[name]=osf)",
    )


async def _provider_route_gap_raw(context: ProbeContext) -> Observation:
    """Bare probe of the shorter attribute set on the documented route (osfpreprints-11)."""
    documented = await context.client.send(
        "osfpreprints.provider-route-attribute-gap.documented",
        Req(url=f"{DOC_PROVIDERS}osf/"),
    )
    legacy = await context.client.send(
        "osfpreprints.provider-route-attribute-gap.legacy",
        Req(url=f"{PROVIDERS}osf/"),
    )
    if documented.response is None or legacy.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    if (
        documented.response.status_code != HTTP_OK
        or legacy.response.status_code != HTTP_OK
    ):
        return Observation(
            reproduced=None,
            details={
                "status_documented": documented.response.status_code,
                "status_legacy": legacy.response.status_code,
            },
        )

    def attributes(recorded: RecordedResponse) -> dict:
        body = recorded.json()
        data = body.get("data") if isinstance(body, dict) else {}
        attrs = data.get("attributes") if isinstance(data, dict) else {}
        return attrs if isinstance(attrs, dict) else {}

    documented_attrs = attributes(documented.response)
    legacy_attrs = attributes(legacy.response)
    reproduced = all(
        field in legacy_attrs and field not in documented_attrs
        for field in ("banner_path", "header_text")
    )
    return Observation(
        reproduced=reproduced,
        details={
            "count": 1,
            "documented_fields": sorted(documented_attrs),
            "legacy_only": [
                field for field in LEGACY_ONLY_FIELDS if field in legacy_attrs
            ],
        },
    )


async def _provider_route_gap_client(context: ProbeContext) -> ClientObservation:
    """The client calls the documented route, so the extras stay None."""
    async with _client(context.credentials) as client:
        record = await client.providers.get("osf")
    return ClientObservation(
        count=1,
        ids=[str(record.id)],
        note="providers.get(osf); legacy-only fields are None",
    )


async def _citation_type_raw(context: ProbeContext) -> Observation:
    """Bare probe of the collided type key on the citation route (osfpreprints-14)."""
    listed = await context.client.send(
        "osfpreprints.citation-type-collision.list",
        Req(url=PREPRINTS, params={"page[size]": "1"}),
    )
    if listed.response is None or listed.response.status_code != HTTP_OK:
        return Observation(reproduced=None, details={"problem": "no_preprint"})
    preprints = _data(listed.response)
    if not preprints:
        return Observation(reproduced=None, details={"problem": "no_preprint"})
    preprint_id = str(preprints[0].get("id"))
    outcome = await context.client.send(
        "osfpreprints.citation-type-collision.citation",
        Req(url=f"{PREPRINTS}{preprint_id}/citation/"),
    )
    if outcome.response is None or outcome.response.status_code != HTTP_OK:
        return Observation(
            reproduced=None,
            details={"problem": "citation_unavailable", "preprint_id": preprint_id},
        )
    body = outcome.response.json()
    data = body.get("data") if isinstance(body, dict) else {}
    attrs = data.get("attributes") if isinstance(data, dict) else {}
    attrs = attrs if isinstance(attrs, dict) else {}
    envelope_type = data.get("type") if isinstance(data, dict) else None
    reproduced = "type" in attrs
    return Observation(
        reproduced=reproduced,
        details={
            "preprint_id": preprint_id,
            "attribute_type": attrs.get("type"),
            "envelope_type": envelope_type,
        },
    )


async def _citation_type_client(context: ProbeContext) -> ClientObservation:
    """The client moves the collided attribute to citation_type."""
    async with _client(context.credentials) as client:
        preprints = await client.preprints.search(page_size=1)
        preprint = preprints.results[0]
        citation: OsfCitation = await client.preprints.citation(str(preprint.id))
    return ClientObservation(
        count=1,
        ids=[str(preprint.id)],
        note=f"preprints.citation; citation_type={citation.citation_type}",
    )


BATTERY = ApiBattery(
    api="osfpreprints",
    error_convention=ErrorConvention.HTTP_STATUS,
    count=_count,
    ids=_ids,
    native_error=_native_error,
    echoed_page_size=_echoed_page_size,
    has_next_link=_has_next_link,
    auth=None,
    min_interval=1.0,
    # OSF metadata carries no CC0 dedication.
    license_allows_excerpt=False,
    cases=[
        BatteryCase(
            probe=Probe.P1,
            request=Req(
                url=PREPRINTS,
                params={"page[size]": "5", "filter[is_published]": "notabool"},
            ),
            baselines={"unfiltered": Req(url=PREPRINTS, params={"page[size]": "5"})},
            client_call=None,
            notes="Invalid boolean value for the typed is_published filter; the client's model would reject the value.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=PREPRINTS,
                params={"page[size]": "5", "filterr[is_published]": "false"},
            ),
            baselines={
                "unfiltered": Req(url=PREPRINTS, params={"page[size]": "5"}),
                "filtered": Req(
                    url=PREPRINTS,
                    params={"page[size]": "5", "filter[is_published]": "false"},
                ),
            },
            client_call=None,
            notes="Misspelled filter key; OSF answers unknown filters with HTTP 400.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(url=PREPRINTS, params={"page[size]": "1000"}),
            requested_size=1000,
            documented_max=DOCUMENTED_PER_PAGE_MAX,
            client_call=_p3_client,
            expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
            notes="page[size]=1000 is 10x the documented cap of 100; the clamp is echoed in links.meta.per_page.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(url=PREPRINTS),
            na_reason="No documented paging window on the OSF list routes.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{PREPRINTS}{MISSING_PREPRINT_ID}/"),
            client_call=_p5_client,
            expected_client_outcome=ClientOutcome.CLIENT_RAISED,
            notes="Syntactically valid preprint id that does not exist (checked live).",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(url=PREPRINTS, params={"page[size]": "1"}),
            notes="Descriptive: quota headers on an ordinary 200.",
        ),
    ],
)


TARGETED = [
    TargetedProbe(
        probe_id="osfpreprints.window-shift",
        api="osfpreprints",
        item_ids=["osfpreprints-03"],
        description="List windows shift while records arrive: four pages of 100 hold fewer than 400 unique ids.",
        expected_upstream_defect=(
            "Newest-first sort plus insertions shifts the window between "
            "requests, so pages skip records."
        ),
        raw=_window_shift_raw,
        client=None,
        repeats=3,
    ),
    TargetedProbe(
        probe_id="osfpreprints.q-ignored",
        api="osfpreprints",
        item_ids=["osfpreprints-05"],
        description="The list routes have no free-text search; a q parameter is silently ignored.",
        expected_upstream_defect=(
            "The q parameter changes nothing in the answer, so a consumer "
            "believes it searched."
        ),
        raw=_q_ignored_raw,
        client=None,
    ),
    TargetedProbe(
        probe_id="osfpreprints.invalid-date-ignored",
        api="osfpreprints",
        item_ids=["osfpreprints-07"],
        description="An unparseable date value in a date filter is silently ignored.",
        expected_upstream_defect=(
            "filter[date_created][gte]=notadate matches the unfiltered total "
            "while a valid date narrows it."
        ),
        expected_client_outcome=ClientOutcome.CLIENT_RAISED,
        raw=_invalid_date_raw,
        client=_invalid_date_client,
    ),
    TargetedProbe(
        probe_id="osfpreprints.provider-name-exact",
        api="osfpreprints",
        item_ids=["osfpreprints-09"],
        description="filter[name] matches the exact name; osf does not match Open Science Framework.",
        expected_upstream_defect=(
            "A valid-looking provider name silently answers zero results for "
            "an existing provider."
        ),
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
        raw=_provider_name_raw,
        client=_provider_name_client,
    ),
    TargetedProbe(
        probe_id="osfpreprints.provider-route-attribute-gap",
        api="osfpreprints",
        item_ids=["osfpreprints-11"],
        description="The documented provider route serves fewer attributes than the legacy alias.",
        expected_upstream_defect=(
            "/providers/preprints/{id}/ lacks banner_path and the other "
            "display fields the legacy /preprint_providers/{id}/ serves."
        ),
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
        raw=_provider_route_gap_raw,
        client=_provider_route_gap_client,
    ),
    TargetedProbe(
        probe_id="osfpreprints.citation-type-collision",
        api="osfpreprints",
        item_ids=["osfpreprints-14"],
        description="The citation route keeps its citation type in the envelope's own type key.",
        expected_upstream_defect=(
            "The citation detail answer carries a citation type such as "
            "webpage in the type member the JSON:API envelope reserves for "
            "its resource type."
        ),
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
        raw=_citation_type_raw,
        client=_citation_type_client,
    ),
]
