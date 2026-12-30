"""The Zenodo conformance battery and targeted probes.

The battery runs on the legacy record search (``/api/records``), the route a
harvest uses. Zenodo reports errors by HTTP status there, so the battery uses
the HTTP_STATUS convention. The OAI-PMH endpoint (``/oai2d``) is not probed:
it has no uniform-battery route of its own here, and its errors arrive with
HTTP 422, not the 200-and-error-element form of the OAI_PMH convention.
"""

from collections.abc import Mapping

from bibliofabric.paging import Page
from bibliofabric.zenodo import (
    ZenodoClient,
    ZenodoRecord,
    ZenodoSettings,
    ZenodoVocabulary,
)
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

BASE_URL = "https://zenodo.org/api"
RECORDS = f"{BASE_URL}/records"

#: Zenodo caps ``size`` at 25 without an access token.
DOCUMENTED_PER_PAGE_MAX = 25
#: ``page * size`` may not cross Elasticsearch's ``max_result_window``.
DOCUMENTED_WINDOW = 10_000

#: A small community whose collapsed and all_versions totals differ
#: (documented 3 versus 99), so the P1 and P2 comparisons are meaningful.
QUERY = "communities:ror-data"

#: Ordinary-success status for descriptive checks.
HTTP_OK = 200


def _count(response: RecordedResponse) -> int | None:
    value = response.json().get("hits", {}).get("total")
    return value if isinstance(value, int) else None


def _ids(response: RecordedResponse) -> list[str]:
    hits = response.json().get("hits", {}).get("hits", [])
    return [str(hit.get("id")) for hit in hits if isinstance(hit, dict)]


def _native_error(response: RecordedResponse) -> None:
    """Zenodo reports errors by status, not in a 200 body."""
    return


def _echoed_page_size(response: RecordedResponse) -> int | None:
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    links = response.json().get("links", {})
    return isinstance(links, dict) and links.get("next") is not None


def _client(credentials: Mapping[str, str]) -> ZenodoClient:
    """Build a ZenodoClient forwarding ``ZENODO_API_TOKEN`` when present."""
    return ZenodoClient(
        ZenodoSettings(_env_file=None),
        api_token=credentials.get("ZENODO_API_TOKEN") or None,
    )


async def _page_observation(
    note: str, page: Page[ZenodoRecord] | Page[ZenodoVocabulary]
) -> ClientObservation:
    total = page.total
    ids = [str(record.id) for record in page.results]
    return ClientObservation(
        count=total if isinstance(total, int) else len(ids),
        returned_count=len(page.results),
        ids=ids,
        note=note,
    )


async def _p1_client(context: ProbeContext) -> ClientObservation:
    """Send the invalid boolean through the client's extra params."""
    async with _client(context.credentials) as client:
        page = await client.records.search(
            query=QUERY, page_size=1, params={"all_versions": "notabool"}
        )
    return await _page_observation("records.search(params all_versions=notabool)", page)


async def _p2_client(context: ProbeContext) -> ClientObservation:
    """Send the misspelled key through the client's extra params."""
    async with _client(context.credentials) as client:
        page = await client.records.search(
            query=QUERY, page_size=1, params={"all_versionz": "true"}
        )
    return await _page_observation("records.search(params all_versionz=true)", page)


async def _p3_client(context: ProbeContext) -> ClientObservation:
    """The client clamps page_size to the dialect's 25 before sending."""
    async with _client(context.credentials) as client:
        page = await client.records.search(page_size=250)
    return await _page_observation("records.search(page_size=250)", page)


async def _p4_client(context: ProbeContext) -> ClientObservation:
    """The client rejects a page whose page*size crosses the window."""
    async with _client(context.credentials) as client:
        page = await client.records.search(page=401, page_size=25)
    return await _page_observation("records.search(page=401)", page)


async def _p5_client(context: ProbeContext) -> ClientObservation:
    """The client maps the 404 of a missing record to NotFoundError."""
    async with _client(context.credentials) as client:
        record = await client.records.get("99999999")
    return ClientObservation(count=1, ids=[str(record.id)], note="records.get(missing)")


async def _all_versions_raw(context: ProbeContext) -> Observation:
    """Bare probe of the all_versions collapse of zenodo-08."""
    without = await context.client.send(
        "zenodo.all-versions-collapse.without",
        Req(url=RECORDS, params={"q": QUERY, "size": "1"}),
    )
    with_all = await context.client.send(
        "zenodo.all-versions-collapse.with",
        Req(url=RECORDS, params={"q": QUERY, "size": "1", "all_versions": "true"}),
    )
    if without.response is None or with_all.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    status_without = without.response.status_code
    status_with = with_all.response.status_code
    if status_without != HTTP_OK or status_with != HTTP_OK:
        return Observation(
            reproduced=None,
            details={"status_without": status_without, "status_with": status_with},
        )
    total_without = _count(without.response)
    total_with = _count(with_all.response)
    if total_without is None or total_with is None:
        return Observation(
            reproduced=None,
            details={"total_without": total_without, "total_with": total_with},
        )
    reproduced = total_with >= 2 * total_without > 0
    return Observation(
        reproduced=reproduced,
        details={"count": total_without, "total_all_versions": total_with},
    )


async def _all_versions_client(context: ProbeContext) -> ClientObservation:
    """The client defaults to the collapsed search (all_versions=False)."""
    async with _client(context.credentials) as client:
        page = await client.records.search(query=QUERY, page_size=1)
    return await _page_observation("records.search(query=communities:ror-data)", page)


async def _vocabularies_raw(context: ProbeContext) -> Observation:
    """Bare probe of the empty vocabulary copies of zenodo-15."""
    vocab = await context.client.send(
        "zenodo.vocabularies-funders-empty.vocab",
        Req(url=f"{BASE_URL}/vocabularies/funders", params={"size": "1"}),
    )
    funders = await context.client.send(
        "zenodo.vocabularies-funders-empty.funders",
        Req(url=f"{BASE_URL}/funders", params={"q": "antonio", "size": "1"}),
    )
    if vocab.response is None or funders.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    if vocab.response.status_code != HTTP_OK or funders.response.status_code != HTTP_OK:
        return Observation(
            reproduced=None,
            details={
                "status_vocab": vocab.response.status_code,
                "status_funders": funders.response.status_code,
            },
        )
    vocab_total = _count(vocab.response)
    funders_total = _count(funders.response)
    if vocab_total is None or funders_total is None:
        return Observation(
            reproduced=None,
            details={"vocab_total": vocab_total, "funders_total": funders_total},
        )
    reproduced = vocab_total == 0 and funders_total > 0
    return Observation(
        reproduced=reproduced,
        details={"count": vocab_total, "funders_total": funders_total},
    )


async def _vocabularies_client(context: ProbeContext) -> ClientObservation:
    """The client routes ``funders`` to the populated top-level route."""
    async with _client(context.credentials) as client:
        page = await client.vocabularies.search("funders", page_size=1)
    return await _page_observation("vocabularies.search(funders)", page)


BATTERY = ApiBattery(
    api="zenodo",
    error_convention=ErrorConvention.HTTP_STATUS,
    count=_count,
    ids=_ids,
    native_error=_native_error,
    echoed_page_size=_echoed_page_size,
    has_next_link=_has_next_link,
    auth=None,
    # /api/records allows 30 requests per minute without a token.
    min_interval=2.0,
    # Zenodo publishes its metadata into the public domain.
    license_allows_excerpt=True,
    cases=[
        BatteryCase(
            probe=Probe.P1,
            request=Req(
                url=RECORDS,
                params={"q": QUERY, "size": "1", "all_versions": "notabool"},
            ),
            baselines={
                "unfiltered": Req(url=RECORDS, params={"q": QUERY, "size": "1"})
            },
            client_call=_p1_client,
            expected_client_outcome=ClientOutcome.CLIENT_RAISED,
            notes="Invalid boolean value for the typed all_versions flag; upstream answers HTTP 400.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=RECORDS,
                params={"q": QUERY, "size": "1", "all_versionz": "true"},
            ),
            baselines={
                "unfiltered": Req(url=RECORDS, params={"q": QUERY, "size": "1"}),
                "filtered": Req(
                    url=RECORDS,
                    params={"q": QUERY, "size": "1", "all_versions": "true"},
                ),
            },
            client_call=_p2_client,
            expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
            notes="Misspelled all_versions key; the filtered baseline collapses to every version.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(url=RECORDS, params={"q": "*", "size": "250"}),
            requested_size=250,
            documented_max=DOCUMENTED_PER_PAGE_MAX,
            client_call=_p3_client,
            expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
            notes="size=250 is 10x the documented anonymous cap of 25.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(url=RECORDS, params={"q": "*", "page": "401", "size": "25"}),
            baselines={
                "first_page": Req(
                    url=RECORDS, params={"q": "*", "page": "1", "size": "25"}
                ),
                "last_in_window_page": Req(
                    url=RECORDS, params={"q": "*", "page": "400", "size": "25"}
                ),
            },
            window=DOCUMENTED_WINDOW,
            client_call=_p4_client,
            expected_client_outcome=ClientOutcome.CLIENT_GUARDED,
            notes="Offset 10000 crosses Elasticsearch's max_result_window.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{RECORDS}/99999999"),
            client_call=_p5_client,
            expected_client_outcome=ClientOutcome.CLIENT_RAISED,
            notes="Syntactically valid record id that does not exist (checked live).",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(url=RECORDS, params={"q": QUERY, "size": "1"}),
            notes="Descriptive: quota headers on an ordinary 200.",
        ),
    ],
)


TARGETED = [
    TargetedProbe(
        probe_id="zenodo.all-versions-collapse",
        api="zenodo",
        item_ids=["zenodo-08"],
        description="Without all_versions=true a search answers one record per concept.",
        expected_upstream_defect=(
            "The default search collapses to the newest version per concept and "
            "nothing in the response marks the collapse."
        ),
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
        raw=_all_versions_raw,
        client=_all_versions_client,
    ),
    TargetedProbe(
        probe_id="zenodo.vocabularies-funders-empty",
        api="zenodo",
        item_ids=["zenodo-15"],
        description="The funders vocabulary answers an empty list while /api/funders is populated.",
        expected_upstream_defect=(
            "/api/vocabularies/funders serves zero hits for a vocabulary that "
            "the top-level /api/funders route serves populated."
        ),
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
        raw=_vocabularies_raw,
        client=_vocabularies_client,
    ),
]
