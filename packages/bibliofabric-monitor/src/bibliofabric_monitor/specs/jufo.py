"""The JUFO publication channel battery and targeted probes.

The v1.1 search route answers a bare JSON array of at most 100 hits and
reports no total; errors arrive with HTTP statuses (404 with an empty body
for a missing channel), so the convention is HTTP_STATUS. The metadata is
not CC0, so body excerpts stay off.
"""

import io
import json as jsonlib
import zipfile
from collections.abc import Mapping

from bibliofabric.jufo import JufoClient
from bibliofabric.jufo.config import JufoSettings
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

#: HTTP status the battery treats as success.
HTTP_OK = 200

BASE_URL = "https://jufo-rest.csc.fi/v1.1"
SEARCH = f"{BASE_URL}/etsi.php"
CHANNEL = f"{BASE_URL}/kanava"
DUMP_URL = "https://jufo-rest.csc.fi/v1.1/massa.json.zip"

#: One answer carries at most 100 hits and no total.
SEARCH_CAP = 100

#: A hyphenated ISSN the database stores, and its compact spelling.
STORED_ISSN = "0262-5253"
COMPACT_ISSN = "02625253"

#: A well-formed channel id that is not registered (checked live 2026-12-06).
MISSING_CHANNEL_ID = "999999"


def _records(response: RecordedResponse) -> list:
    body = response.json()
    return body if isinstance(body, list) else []


def _count(response: RecordedResponse) -> int | None:
    return len(_records(response))


def _ids(response: RecordedResponse) -> list[str]:
    return [
        str(item.get("Jufo_ID"))
        for item in _records(response)
        if isinstance(item, dict) and item.get("Jufo_ID")
    ]


def _native_error(response: RecordedResponse) -> str | None:
    """Errors arrive with statuses; a miss is an empty array, not a body field."""
    return None


def _echoed_page_size(response: RecordedResponse) -> int | None:
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    return False


def _client(credentials: Mapping[str, str]) -> JufoClient:
    return JufoClient(JufoSettings(_env_file=None))


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        channel = await client.channels.get(MISSING_CHANNEL_ID)
    return ClientObservation(
        count=1,
        ids=[channel.jufo_id] if channel.jufo_id else [],
        note=f"channels.get({MISSING_CHANNEL_ID!r})",
    )


async def _search_cap_raw(context: ProbeContext) -> Observation:
    """nimi=journal answers exactly 100 hits with no total and no paging."""
    outcome = await context.client.send(
        "jufo.search-cap.raw", Req(url=SEARCH, params={"nimi": "journal"})
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    records = (
        _records(outcome.response) if outcome.response.status_code == HTTP_OK else []
    )
    return Observation(
        reproduced=(
            outcome.response.status_code == HTTP_OK
            and isinstance(outcome.response.json(), list)
            and len(records) == SEARCH_CAP
        ),
        details={
            "status": outcome.response.status_code,
            "hits": len(records),
            "is_bare_array": isinstance(outcome.response.json(), list),
        },
    )


async def _search_cap_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.journals.search(query="journal")
    return ClientObservation(
        count=len(page.results),
        ids=[str(hit.jufo_id) for hit in page.results[:10]],
        note="journals.search(query='journal'); one page, no total",
    )


async def _ignored_param_raw(context: ProbeContext) -> Observation:
    """nime=journal is ignored and answers the first 100 records of everything."""
    typo = await context.client.send(
        "jufo.ignored-param.raw-typo", Req(url=SEARCH, params={"nime": "journal"})
    )
    match_all = await context.client.send(
        "jufo.ignored-param.raw-match-all", Req(url=SEARCH)
    )
    intended = await context.client.send(
        "jufo.ignored-param.raw-intended", Req(url=SEARCH, params={"nimi": "journal"})
    )
    if typo.response is None or match_all.response is None or intended.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    return Observation(
        reproduced=(
            typo.response.status_code == HTTP_OK
            and _ids(typo.response) == _ids(match_all.response)
            and _ids(typo.response) != _ids(intended.response)
        ),
        details={
            "status_typo": typo.response.status_code,
            "ids_equal_match_all": _ids(typo.response) == _ids(match_all.response),
            "ids_equal_intended": _ids(typo.response) == _ids(intended.response),
        },
    )


async def _issn_spelling_raw(context: ProbeContext) -> Observation:
    """issn=02625253 answers [] where the hyphenated spelling matches."""
    compact = await context.client.send(
        "jufo.issn-spelling.raw-compact", Req(url=SEARCH, params={"issn": COMPACT_ISSN})
    )
    stored = await context.client.send(
        "jufo.issn-spelling.raw-stored", Req(url=SEARCH, params={"issn": STORED_ISSN})
    )
    if compact.response is None or stored.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    return Observation(
        reproduced=(
            compact.response.status_code == HTTP_OK
            and stored.response.status_code == HTTP_OK
            and len(_records(compact.response)) == 0
            and len(_records(stored.response)) > 0
        ),
        details={
            "status_compact": compact.response.status_code,
            "hits_compact": len(_records(compact.response)),
            "status_stored": stored.response.status_code,
            "hits_stored": len(_records(stored.response)),
        },
    )


async def _issn_spelling_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        hits = await client.journals.by_issn(COMPACT_ISSN)
    return ClientObservation(
        count=len(hits),
        ids=[str(hit.jufo_id) for hit in hits[:5]],
        note=f"journals.by_issn({COMPACT_ISSN!r}); the client normalizes the spelling",
    )


async def _download_dump(context: ProbeContext, ref: str) -> bytes | None:
    outcome = await context.client.send(ref, Req(url=DUMP_URL))
    if outcome.response is None or outcome.response.status_code != HTTP_OK:
        return None
    return outcome.response.body


async def _dump_route_keys_raw(context: ProbeContext) -> Observation:
    """The nightly dump and the single-channel route disagree about fields."""
    body = await _download_dump(context, "jufo.dump-route-keys.raw-dump")
    if body is None:
        return Observation(reproduced=None, details={"problem": "dump_download"})
    with zipfile.ZipFile(io.BytesIO(body)) as archive:
        members = [name for name in archive.namelist() if name.endswith(".json")]
        if len(members) != 1:
            return Observation(
                reproduced=None, details={"problem": "dump_members", "members": members}
            )
        dump_records = jsonlib.loads(archive.read(members[0]))
    if not dump_records:
        return Observation(reproduced=None, details={"problem": "empty_dump"})
    dump_keys = set(dump_records[0].keys())
    channel_id = dump_records[0].get("Jufo_ID")
    if not channel_id:
        return Observation(reproduced=None, details={"problem": "no_jufo_id"})
    route = await context.client.send(
        "jufo.dump-route-keys.raw-route", Req(url=f"{CHANNEL}/{channel_id}")
    )
    if route.response is None or route.response.status_code != HTTP_OK:
        return Observation(
            reproduced=None,
            details={
                "problem": "route",
                "status": route.response.status_code if route.response else None,
            },
        )
    try:
        payload = route.response.json()
    except ValueError:
        return Observation(reproduced=None, details={"problem": "invalid_json"})
    route_obj = payload[0] if isinstance(payload, list) and payload else payload
    if not isinstance(route_obj, dict):
        return Observation(
            reproduced=None,
            details={"problem": "unexpected_shape", "type": type(payload).__name__},
        )
    route_keys = set(route_obj.keys())
    only_dump = sorted(dump_keys - route_keys)
    only_route = sorted(route_keys - dump_keys)
    return Observation(
        reproduced=bool(only_dump) and bool(only_route),
        details={
            "channel_id": channel_id,
            "keys_only_in_dump": only_dump,
            "keys_only_on_route": only_route,
        },
    )


async def _type_spellings_raw(context: ProbeContext) -> Observation:
    """The dump carries both 'Lehti/sarja' and the variant 'Lehti/Sarja'."""
    body = await _download_dump(context, "jufo.type-spellings.raw-dump")
    if body is None:
        return Observation(reproduced=None, details={"problem": "dump_download"})
    with zipfile.ZipFile(io.BytesIO(body)) as archive:
        members = [name for name in archive.namelist() if name.endswith(".json")]
        if len(members) != 1:
            return Observation(
                reproduced=None, details={"problem": "dump_members", "members": members}
            )
        dump_records = jsonlib.loads(archive.read(members[0]))
    spellings: dict[str, int] = {}
    for record in dump_records:
        if isinstance(record, dict):
            value = record.get("Type")
            if value is not None:
                spellings[str(value)] = spellings.get(str(value), 0) + 1
    reproduced = "Lehti/sarja" in spellings and "Lehti/Sarja" in spellings
    return Observation(
        reproduced=reproduced,
        details={"spellings": spellings},
    )


BATTERY = ApiBattery(
    api="jufo",
    error_convention=ErrorConvention.HTTP_STATUS,
    count=_count,
    ids=_ids,
    native_error=_native_error,
    echoed_page_size=_echoed_page_size,
    has_next_link=_has_next_link,
    auth=None,
    min_interval=1.0,
    license_allows_excerpt=False,
    cases=[
        BatteryCase(
            probe=Probe.P1,
            request=Req(url=SEARCH, params={"issn": "notanissn"}),
            baselines={"unfiltered": Req(url=SEARCH, params={"nimi": "journal"})},
            notes="Invalid value for the typed issn filter; a miss answers a "
            "200 empty array, so a status-only reader records a false empty.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(url=SEARCH, params={"nime": "journal"}),
            baselines={
                "unfiltered": Req(url=SEARCH),
                "filtered": Req(url=SEARCH, params={"issn": STORED_ISSN}),
            },
            notes="Typo of the nimi key; the ignored typo answers the first 100 "
            "records of the whole database (the unfiltered match-all answer).",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(url=SEARCH, params={"nimi": "journal"}),
            na_reason="The v1.1 search route has no page-size parameter: every "
            "answer carries at most 100 hits with no paging at all (the "
            "one-page cap is the targeted jufo.search-cap probe).",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(url=SEARCH, params={"nimi": "journal"}),
            na_reason="Neither version documents a paging window: v1.1 does "
            "not page, and v2 answers carry no total, so no documented window "
            "exists to page past.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{CHANNEL}/{MISSING_CHANNEL_ID}"),
            client_call=_p5_client,
            notes="Well-formed channel id that is not registered; live check "
            "answered 404 with an empty body, so the miss is loud.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(url=SEARCH, params={"nimi": "journal"}),
            notes="Descriptive: which quota headers an ordinary 200 carries.",
        ),
    ],
)

TARGETED = [
    TargetedProbe(
        probe_id="jufo.search-cap",
        api="jufo",
        item_ids=["jufo-01"],
        description=(
            "The search route pages nothing: every answer carries at most 100 "
            "hits as a bare array with no total and no paging parameters, so "
            "larger match sets are silently cut."
        ),
        expected_upstream_defect=(
            "A broad name search silently drops every record past 100 with no "
            "signal in the answer."
        ),
        raw=_search_cap_raw,
        client=_search_cap_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
    ),
    TargetedProbe(
        probe_id="jufo.ignored-param",
        api="jufo",
        item_ids=["jufo-02"],
        description=(
            "The misspelled criterion nime=journal is ignored and answers the "
            "first 100 records of the whole database instead of the intended "
            "name search."
        ),
        expected_upstream_defect=(
            "Unknown query parameters are ignored, so a typo silently replaces "
            "the intended query with an unfiltered one."
        ),
        raw=_ignored_param_raw,
        client=None,
        expected_client_outcome=None,
    ),
    TargetedProbe(
        probe_id="jufo.issn-spelling",
        api="jufo",
        item_ids=["jufo-03"],
        description=(
            "The issn parameter matches the stored spelling literally: the "
            "compact 02625253 answers [] where the hyphenated 0262-5253 "
            "matches one record."
        ),
        expected_upstream_defect=(
            "A valid identifier in the compact spelling silently answers the "
            "wrong empty, so the consumer drops a real channel."
        ),
        raw=_issn_spelling_raw,
        client=_issn_spelling_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
    ),
    TargetedProbe(
        probe_id="jufo.dump-route-keys",
        api="jufo",
        item_ids=["jufo-07"],
        description=(
            "The nightly dump and the single-channel route disagree about "
            "fields: nine keys appear only in the dump and eleven route fields "
            "never appear in dump records."
        ),
        expected_upstream_defect=(
            "Dump-only consumers silently store records without the "
            "route-only values, which is incomplete data."
        ),
        raw=_dump_route_keys_raw,
        client=None,
        expected_client_outcome=None,
    ),
    TargetedProbe(
        probe_id="jufo.type-spellings",
        api="jufo",
        item_ids=["jufo-09"],
        description=(
            "The dump carries both Lehti/sarja and the variant spelling "
            "Lehti/Sarja, so enum-style matching on the documented spelling "
            "silently misses the variant records."
        ),
        expected_upstream_defect=(
            "A filter or aggregation matching the exact documented spelling "
            "silently drops the variant records."
        ),
        raw=_type_spellings_raw,
        client=None,
        expected_client_outcome=None,
    ),
]
