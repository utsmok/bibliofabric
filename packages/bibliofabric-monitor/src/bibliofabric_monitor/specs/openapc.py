"""The OpenAPC release archive conformance battery and targeted probes.

OpenAPC publishes versioned release snapshots on Zenodo under concept record
``6883472`` (``10.5281/zenodo.6883472``). The battery exercises Zenodo's
``/api/records/{version_id}/versions`` route using the pinned OpenAPC anchor
record ``25017716`` (release ``v5.17.2-1-0``) and verifies ``OpenapcClient``'s
concept-to-version anchoring, page-size clamping, and window guards. Zenodo
signals errors by HTTP status (HTTP_STATUS), limits anonymous requests to 30
per minute (``min_interval=2.0``), and publishes metadata into the public
domain (``license_allows_excerpt=True``).
"""

from collections.abc import Mapping

from bibliofabric.openapc import DEFAULT_CONCEPT_ID, OpenapcClient, OpenapcSettings
from bibliofabric.openapc.models import OpenapcRelease
from bibliofabric.paging import Page
from bibliofabric_monitor.classify import ClientOutcome
from bibliofabric_monitor.spec import (
    ApiBattery,
    AuthResult,
    BatteryCase,
    ClientObservation,
    ErrorConvention,
    Observation,
    Probe,
    ProbeContext,
    Req,
    TargetedProbe,
    status_unobserved,
)
from bibliofabric_monitor.transport import RecordedResponse

BASE_URL = "https://zenodo.org/api"
RECORDS_URL = f"{BASE_URL}/records"

#: Pinned OpenAPC version record id (v5.17.2-1-0, verified live 2026-12-09).
ANCHOR_RECORD_ID = 25017716
VERSIONS_URL = f"{RECORDS_URL}/{ANCHOR_RECORD_ID}/versions"

#: Zenodo anonymous page-size maximum on versions/search routes.
DOCUMENTED_PER_PAGE_MAX = 25
#: Elasticsearch max_result_window enforced by Zenodo.
DOCUMENTED_WINDOW = 10_000
#: Syntactically valid Zenodo record id that does not exist.
MISSING_RECORD_ID = 99999999

HTTP_OK = 200
HTTP_NOT_FOUND = 404


def _auth(credentials: Mapping[str, str]) -> AuthResult | None:
    token = credentials.get("OPENAPC_API_TOKEN")
    if token:
        return AuthResult(headers={"Authorization": f"Bearer {token}"})
    return None


def _count(response: RecordedResponse) -> int | None:
    try:
        body = response.json()
    except ValueError:
        return None
    if isinstance(body, dict):
        hits = body.get("hits")
        if isinstance(hits, dict) and isinstance(hits.get("total"), int):
            return hits["total"]
    return None


def _ids(response: RecordedResponse) -> list[str]:
    try:
        body = response.json()
    except ValueError:
        return []
    if not isinstance(body, dict):
        return []
    hits = body.get("hits")
    if not isinstance(hits, dict) or not isinstance(hits.get("hits"), list):
        return []
    return [
        str(hit["id"])
        for hit in hits["hits"]
        if isinstance(hit, dict) and hit.get("id") is not None
    ]


def _native_error(response: RecordedResponse) -> str | None:
    """Zenodo reports errors by HTTP status."""
    return None


def _echoed_page_size(response: RecordedResponse) -> int | None:
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    try:
        body = response.json()
    except ValueError:
        return False
    if isinstance(body, dict) and isinstance(body.get("links"), dict):
        return body["links"].get("next") is not None
    return False


def _client(credentials: Mapping[str, str]) -> OpenapcClient:
    """Build an OpenapcClient forwarding ``OPENAPC_API_TOKEN`` when present."""
    token = credentials.get("OPENAPC_API_TOKEN") or None
    return OpenapcClient(
        OpenapcSettings(_env_file=None, api_token=token),
        mailto=credentials.get("MONITOR_MAILTO"),
    )


def _page_observation(note: str, page: Page[OpenapcRelease]) -> ClientObservation:
    ids = [str(release.record_id) for release in page.results]
    return ClientObservation(
        count=page.total if isinstance(page.total, int) else len(ids),
        returned_count=len(page.results),
        ids=ids,
        note=note,
    )


async def _p3_client(context: ProbeContext) -> ClientObservation:
    """The client clamps page_size to Zenodo's cap of 25 before sending."""
    async with _client(context.credentials) as client:
        page = await client.releases.list(page_size=250)
    return _page_observation("releases.list(page_size=250)", page)


async def _p4_client(context: ProbeContext) -> ClientObservation:
    """The client guards locally against pages crossing Zenodo's 10,000 window."""
    async with _client(context.credentials) as client:
        page = await client.releases.list(page=401, page_size=25)
    return _page_observation("releases.list(page=401, page_size=25)", page)


async def _p5_client(context: ProbeContext) -> ClientObservation:
    """The client maps the 404 of a missing record id to NotFoundError."""
    async with _client(context.credentials) as client:
        release = await client.releases.resolve(record_id=MISSING_RECORD_ID)
    return ClientObservation(
        count=1,
        ids=[str(release.record_id)],
        note=f"releases.resolve(record_id={MISSING_RECORD_ID})",
    )


async def _concept_versions_404_raw(context: ProbeContext) -> Observation:
    """GET /records/{concept_id}/versions answers 404; a version id is required."""
    auth = _auth(context.credentials)
    headers = auth.headers if auth else {}
    concept = await context.client.send(
        "openapc.concept-versions-404.concept",
        Req(url=f"{RECORDS_URL}/{DEFAULT_CONCEPT_ID}/versions", headers=headers),
    )
    anchor = await context.client.send(
        "openapc.concept-versions-404.anchor",
        Req(url=VERSIONS_URL, params={"size": "1"}, headers=headers),
    )
    if concept.response is None or anchor.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    concept_status = concept.response.status_code
    anchor_status = anchor.response.status_code
    if anchor_status != HTTP_OK or status_unobserved(concept_status):
        return Observation(
            reproduced=None,
            details={"concept_status": concept_status, "anchor_status": anchor_status},
        )
    return Observation(
        reproduced=concept_status == HTTP_NOT_FOUND and anchor_status == HTTP_OK,
        details={
            "concept_status": concept_status,
            "anchor_status": anchor_status,
            "count": _count(anchor.response),
        },
    )


async def _concept_versions_404_client(context: ProbeContext) -> ClientObservation:
    """OpenapcClient resolves the concept redirect to an anchor version id first."""
    async with _client(context.credentials) as client:
        page = await client.releases.list(page_size=1)
    return ClientObservation(
        count=page.total,
        returned_count=len(page.results),
        returned_silent=False,
        ids=[str(release.record_id) for release in page.results],
        note="releases.list(page_size=1) anchored via concept redirect",
    )


BATTERY = ApiBattery(
    api="openapc",
    error_convention=ErrorConvention.HTTP_STATUS,
    count=_count,
    ids=_ids,
    native_error=_native_error,
    echoed_page_size=_echoed_page_size,
    has_next_link=_has_next_link,
    auth=_auth,
    # Zenodo anonymous limit is 30 requests per minute on search/versions routes.
    min_interval=2.0,
    # Zenodo publishes record metadata into the public domain.
    license_allows_excerpt=True,
    follow_redirects=True,
    cases=[
        BatteryCase(
            probe=Probe.P1,
            request=Req(url=VERSIONS_URL, params={"size": "notanumber"}),
            baselines={"unfiltered": Req(url=VERSIONS_URL, params={"size": "1"})},
            notes="Invalid integer for the typed size parameter on the versions route.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(url=VERSIONS_URL, params={"size": "1"}),
            na_reason="Zenodo's /versions route lists the full release family "
            "and has no filter parameters whose key can be misspelled.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(url=VERSIONS_URL, params={"size": "250"}),
            requested_size=250,
            documented_max=DOCUMENTED_PER_PAGE_MAX,
            client_call=_p3_client,
            expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
            notes="size=250 is 10x Zenodo's anonymous cap of 25.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(url=VERSIONS_URL, params={"page": "401", "size": "25"}),
            baselines={
                "first_page": Req(url=VERSIONS_URL, params={"page": "1", "size": "25"}),
                "last_in_window_page": Req(
                    url=VERSIONS_URL, params={"page": "40", "size": "25"}
                ),
            },
            window=DOCUMENTED_WINDOW,
            client_call=_p4_client,
            expected_client_outcome=ClientOutcome.CLIENT_GUARDED,
            notes="page=401 at size=25 crosses Zenodo's 10,000 result window; "
            "the client guards locally with ConfigurationError.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{RECORDS_URL}/{MISSING_RECORD_ID}"),
            client_call=_p5_client,
            expected_client_outcome=ClientOutcome.CLIENT_RAISED,
            notes="Syntactically valid Zenodo record id that does not exist.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(url=VERSIONS_URL, params={"size": "1"}),
            notes="Descriptive: quota headers on an ordinary 200 versions read.",
        ),
    ],
)

TARGETED = [
    TargetedProbe(
        probe_id="openapc.concept-versions-404",
        api="openapc",
        description="GET /api/records/{concept_id}/versions answers HTTP 404 "
        "for the OpenAPC concept record 6883472; Zenodo requires a version "
        "record id on that route.",
        expected_upstream_defect=(
            "Calling /versions directly on the concept record id fails with "
            "404 instead of listing the family."
        ),
        raw=_concept_versions_404_raw,
        client=_concept_versions_404_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
    ),
]
