"""The Wikidata conformance battery and targeted probes.

The battery targets the Action API (``wbsearchentities`` and
``wbgetentities``), which is the route family the bibliofabric client
searches and looks entities up on. Wikidata answers every Action API
error with HTTP 200 and an ``{"error": ...}`` body, so the battery runs
under the ``AD_HOC_BODY`` convention and a rejected probe classifies as
BODY_SIGNALLED rather than silent.
"""

from collections.abc import Mapping

from bibliofabric.wikidata import WikidataClient, WikidataSettings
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

ACTION_API = "https://www.wikidata.org/w/api.php"

#: wbsearchentities accepts at most 50 results per request.
DOCUMENTED_LIMIT_MAX = 50

#: A confirmed never-existing item id above the highest assigned number
#: (verified live 2026-12-06: wbgetentities answers the no-such-entity error).
MISSING_ID_HIGH = "Q999999999999"
#: A deleted or never-used item id below the highest number; wbgetentities
#: answers a success stub carrying ``missing: ""`` for it.
MISSING_ID_STUB = "Q54446106"


#: Ordinary-success status for descriptive checks.
HTTP_OK = 200
#: The REST label route answers 404 resource-not-found.
HTTP_NOT_FOUND = 404


def _json(response: RecordedResponse) -> object:
    try:
        return response.json()
    except ValueError:
        return None


def _search_results(response: RecordedResponse) -> list[dict]:
    body = _json(response)
    if isinstance(body, dict) and isinstance(body.get("search"), list):
        return [item for item in body["search"] if isinstance(item, dict)]
    return []


def _count(response: RecordedResponse) -> int | None:
    return len(_search_results(response))


def _ids(response: RecordedResponse) -> list[str]:
    return [
        str(item["id"])
        for item in _search_results(response)
        if item.get("id") is not None
    ]


def _native_error(response: RecordedResponse) -> str | None:
    body = _json(response)
    if not isinstance(body, dict) or not isinstance(body.get("error"), dict):
        return None
    error = body["error"]
    info = error.get("info")
    code = error.get("code")
    if info is not None and code is not None:
        return f"{code}: {info}"
    return str(code if code is not None else info)


def _echoed_page_size(response: RecordedResponse) -> int | None:
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    body = _json(response)
    if not isinstance(body, dict):
        return False
    searchinfo = body.get("searchinfo")
    return isinstance(searchinfo, dict) and searchinfo.get("offset") is not None


def _client(credentials: Mapping[str, str]) -> WikidataClient:
    """Build a WikidataClient from the host credentials (none are needed)."""
    return WikidataClient(
        WikidataSettings(_env_file=None), mailto=credentials.get("MONITOR_MAILTO")
    )


async def _p3_client(context: ProbeContext) -> ClientObservation:
    """The client clamps the page size to 50 instead of sending the error."""
    async with _client(context.credentials) as client:
        page = await client.entities.search(
            query="tolkien", language="en", page_size=500
        )
    return ClientObservation(
        count=len(page),
        ids=[str(r.id) for r in page],
        note="entities.search(limit=500)",
    )


async def _p4_client(context: ProbeContext) -> ClientObservation:
    """The client walks the continue offset; page 501 lands at offset 10000."""
    async with _client(context.credentials) as client:
        page = await client.entities.search(
            query="a", language="en", page=501, page_size=20
        )
    return ClientObservation(
        count=len(page), ids=[str(r.id) for r in page], note="entities.search(page=501)"
    )


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        entity = await client.entities.get(MISSING_ID_HIGH)
    return ClientObservation(
        count=1, ids=[str(entity.id)], note="entities.get(missing)"
    )


async def _error_200_raw(context: ProbeContext) -> Observation:
    outcome = await context.client.send(
        "wikidata.error-200.raw",
        Req(
            url=ACTION_API,
            params={
                "action": "wbgetentities",
                "ids": MISSING_ID_HIGH,
                "format": "json",
            },
        ),
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    status = outcome.response.status_code
    body = _json(outcome.response)
    error = body.get("error") if isinstance(body, dict) else None
    code = error.get("code") if isinstance(error, dict) else None
    return Observation(
        reproduced=status == HTTP_OK and code == "no-such-entity",
        details={"status": status, "error_code": code},
    )


async def _error_200_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        entity = await client.entities.get(MISSING_ID_HIGH)
    return ClientObservation(
        count=1, ids=[str(entity.id)], note="entities.get(missing)"
    )


async def _two_channels_raw(context: ProbeContext) -> Observation:
    stub = await context.client.send(
        "wikidata.unknown-id-two-channels.stub",
        Req(
            url=ACTION_API,
            params={
                "action": "wbgetentities",
                "ids": MISSING_ID_STUB,
                "format": "json",
            },
        ),
    )
    failure = await context.client.send(
        "wikidata.unknown-id-two-channels.error",
        Req(
            url=ACTION_API,
            params={
                "action": "wbgetentities",
                "ids": MISSING_ID_HIGH,
                "format": "json",
            },
        ),
    )
    if stub.response is None or failure.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    stub_body = _json(stub.response)
    entities = stub_body.get("entities", {}) if isinstance(stub_body, dict) else {}
    stub_entity = entities.get(MISSING_ID_STUB)
    stub_missing = isinstance(stub_entity, dict) and stub_entity.get("missing") == ""
    failure_body = _json(failure.response)
    error = failure_body.get("error") if isinstance(failure_body, dict) else None
    error_code = error.get("code") if isinstance(error, dict) else None
    return Observation(
        reproduced=stub_missing and error_code == "no-such-entity",
        details={
            "stub_status": stub.response.status_code,
            "stub_missing": stub_missing,
            "error_status": failure.response.status_code,
            "error_code": error_code,
        },
    )


async def _two_channels_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        entity = await client.entities.get(MISSING_ID_STUB)
    return ClientObservation(
        count=1, ids=[str(entity.id)], note="entities.get(stub id)"
    )


async def _narrowing_params_raw(context: ProbeContext) -> Observation:
    outcome = await context.client.send(
        "wikidata.ignored-narrowing-params.raw",
        Req(
            url=ACTION_API,
            params={
                "action": "wbformatentities",
                "ids": "Q42",
                "props": "labels",
                "format": "json",
            },
        ),
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    status = outcome.response.status_code
    body = _json(outcome.response)
    formatted = body.get("wbformatentities") if isinstance(body, dict) else None
    warnings = body.get("warnings") if isinstance(body, dict) else None
    warned = isinstance(warnings, (dict, list)) and "props" in str(warnings)
    return Observation(
        reproduced=status == HTTP_OK and bool(formatted) and warned,
        details={
            "status": status,
            "formatted_count": len(formatted) if isinstance(formatted, dict) else 0,
            "warned_on_props": warned,
        },
    )


async def _q42_label_raw(context: ProbeContext) -> Observation:
    rest = await context.client.send(
        "wikidata.q42-english-label.rest",
        Req(
            url=(
                "https://www.wikidata.org/w/rest.php/wikibase/v1"
                "/entities/items/Q42/labels/en"
            ),
            headers={"Accept": "application/json"},
        ),
    )
    action = await context.client.send(
        "wikidata.q42-english-label.action",
        Req(
            url=ACTION_API,
            params={
                "action": "wbgetentities",
                "ids": "Q42",
                "languages": "en",
                "props": "labels",
                "format": "json",
            },
        ),
    )
    if rest.response is None or action.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    rest_status = rest.response.status_code
    action_body = _json(action.response)
    labels = {}
    if isinstance(action_body, dict):
        entity = action_body.get("entities", {}).get("Q42", {})
        labels = entity.get("labels", {})
    return Observation(
        reproduced=rest_status == HTTP_NOT_FOUND and "en" not in labels,
        details={
            "rest_status": rest_status,
            "action_status": action.response.status_code,
            "label_languages": sorted(labels),
        },
    )


async def _q42_label_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        term = await client.items.label("Q42", "en")
    return ClientObservation(
        count=1,
        ids=["Q42"],
        note=f"items.label(Q42, en) -> {term.value!r}",
    )


BATTERY = ApiBattery(
    api="wikidata",
    error_convention=ErrorConvention.AD_HOC_BODY,
    count=_count,
    ids=_ids,
    native_error=_native_error,
    echoed_page_size=_echoed_page_size,
    has_next_link=_has_next_link,
    auth=None,
    min_interval=1.0,
    license_allows_excerpt=True,
    cases=[
        BatteryCase(
            probe=Probe.P1,
            request=Req(
                url=ACTION_API,
                params={
                    "action": "wbsearchentities",
                    "search": "tolkien",
                    "language": "en",
                    "limit": "abc",
                    "format": "json",
                },
            ),
            baselines={
                "unfiltered": Req(
                    url=ACTION_API,
                    params={
                        "action": "wbsearchentities",
                        "search": "tolkien",
                        "language": "en",
                        "limit": "20",
                        "format": "json",
                    },
                )
            },
            notes="limit is an integer parameter; invalid values answer the "
            "200 error envelope (badinteger).",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=ACTION_API,
                params={
                    "action": "wbsearchentities",
                    "search": "tolkien",
                    "language": "en",
                    "typ": "item",
                    "limit": "20",
                    "format": "json",
                },
            ),
            baselines={
                "unfiltered": Req(
                    url=ACTION_API,
                    params={
                        "action": "wbsearchentities",
                        "search": "tolkien",
                        "language": "en",
                        "limit": "20",
                        "format": "json",
                    },
                ),
                "filtered": Req(
                    url=ACTION_API,
                    params={
                        "action": "wbsearchentities",
                        "search": "tolkien",
                        "language": "en",
                        "type": "item",
                        "limit": "20",
                        "format": "json",
                    },
                ),
            },
            notes="MediaWiki warns about unrecognized parameters in the body "
            "and serves the request; the count extractor only sees results, "
            "so this probe cannot see the warning. See wikidata-05 for the "
            "warning-visible variant.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(
                url=ACTION_API,
                params={
                    "action": "wbsearchentities",
                    "search": "tolkien",
                    "language": "en",
                    "limit": "500",
                    "format": "json",
                },
            ),
            requested_size=500,
            documented_max=DOCUMENTED_LIMIT_MAX,
            client_call=_p3_client,
            expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
            notes="Wikidata rejects limit above 50 with the 200 error "
            "envelope; the client clamps to 50 before sending.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(
                url=ACTION_API,
                params={
                    "action": "wbsearchentities",
                    "search": "a",
                    "language": "en",
                    "limit": "20",
                    "continue": "10000",
                    "format": "json",
                },
            ),
            baselines={
                "first_page": Req(
                    url=ACTION_API,
                    params={
                        "action": "wbsearchentities",
                        "search": "a",
                        "language": "en",
                        "limit": "20",
                        "format": "json",
                    },
                ),
                "last_in_window_page": Req(
                    url=ACTION_API,
                    params={
                        "action": "wbsearchentities",
                        "search": "a",
                        "language": "en",
                        "limit": "20",
                        "continue": "9980",
                        "format": "json",
                    },
                ),
            },
            window=10000,
            client_call=_p4_client,
            expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
            notes="MediaWiki caps search continuation at 10000; past it the "
            "route answers an empty search list with no error.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(
                url=ACTION_API,
                params={
                    "action": "wbgetentities",
                    "ids": MISSING_ID_HIGH,
                    "format": "json",
                },
            ),
            client_call=_p5_client,
            expected_client_outcome=ClientOutcome.CLIENT_RAISED,
            notes=MISSING_ID_HIGH
            + " confirmed nonexistent live on 2026-12-06 (no-such-entity).",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(
                url=ACTION_API,
                params={
                    "action": "wbsearchentities",
                    "search": "tolkien",
                    "language": "en",
                    "limit": "1",
                    "format": "json",
                },
            ),
            notes="Descriptive: quota headers on an ordinary 200.",
        ),
    ],
)


TARGETED = [
    TargetedProbe(
        probe_id="wikidata.action-error-200",
        api="wikidata",
        item_ids=["wikidata-01"],
        description="A hard client-input error answers 200 with the "
        "no-such-entity error envelope instead of a 4xx status.",
        expected_upstream_defect="HTTP 200 with an error body for a "
        "client-input failure.",
        raw=_error_200_raw,
        client=_error_200_client,
        expected_client_outcome=ClientOutcome.CLIENT_RAISED,
    ),
    TargetedProbe(
        probe_id="wikidata.unknown-id-two-channels",
        api="wikidata",
        item_ids=["wikidata-02"],
        description="Unknown ids answer through two channels: a success stub "
        "with missing:'' for a lower id, the error envelope for an id above "
        "the highest item number.",
        expected_upstream_defect="The same condition (unknown id) takes a "
        "record-shaped success stub or a hard error depending on the id "
        "range.",
        raw=_two_channels_raw,
        client=_two_channels_client,
        expected_client_outcome=ClientOutcome.CLIENT_RAISED,
    ),
    TargetedProbe(
        probe_id="wikidata.ignored-narrowing-params",
        api="wikidata",
        item_ids=["wikidata-05"],
        description="wbformatentities answers its full output and only a "
        "body warning when asked to narrow with props=labels.",
        expected_upstream_defect="Optional narrowing parameters are dropped "
        "with a body warning; the full answer arrives anyway.",
        raw=_narrowing_params_raw,
        client=None,
    ),
    TargetedProbe(
        probe_id="wikidata.q42-english-label",
        api="wikidata",
        item_ids=["wikidata-10"],
        description="Q42 answers with no English label in the Action API "
        "label map while the REST label route 404s, and search still "
        "matches Q42 on that label.",
        expected_upstream_defect="A major entity misses its English label in "
        "every read shape; the two client helpers disagree (None vs raise).",
        raw=_q42_label_raw,
        client=_q42_label_client,
        expected_client_outcome=ClientOutcome.CLIENT_RAISED,
    ),
]
