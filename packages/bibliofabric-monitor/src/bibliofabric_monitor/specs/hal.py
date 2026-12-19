"""The HAL conformance battery and targeted probes.

HAL's Solr service signals rejected queries with HTTP 200 and an
``{"error": {"msg": ...}}`` body, so the battery runs under
AD_HOC_BODY and a rejected probe classifies as BODY_SIGNALLED. The
count extractor reads the documents on the page (HAL echoes neither a
page size nor a next link outside cursor requests), so the documented
rows cap of 10000 shows up as a silent clamp.
"""

from collections.abc import Mapping

from bibliofabric.hal import HalClient, HalSettings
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

SEARCH_URL = "https://api.archives-ouvertes.fr/search"
INSTANCE_URL = "https://api.archives-ouvertes.fr/ref/instance"

#: HAL caps rows at 10000 records per request.
DOCUMENTED_ROWS_MAX = 10000
#: Ordinary-success status for descriptive checks.
HTTP_OK = 200
#: The default page size rows=abc silently falls back to.
DEFAULT_ROWS = 30

#: A syntactically valid document docid that does not exist (numeric, no
#: record matches); confirmed live 2026-12-06: numFound 0, docs empty.
MISSING_DOCID = "9999999"
#: A real document docid (hal-03923934); HAL docids carry no leading zero.
KNOWN_DOCID = "3923934"


def _json(response: RecordedResponse) -> object:
    try:
        return response.json()
    except ValueError:
        return None


def _solr_response(response: RecordedResponse) -> dict:
    body = _json(response)
    solr = body.get("response") if isinstance(body, dict) else None
    return solr if isinstance(solr, dict) else {}


def _docs(response: RecordedResponse) -> list[dict]:
    docs = _solr_response(response).get("docs")
    if isinstance(docs, list):
        return [doc for doc in docs if isinstance(doc, dict)]
    return []


def _count(response: RecordedResponse) -> int | None:
    return len(_docs(response))


def _ids(response: RecordedResponse) -> list[str]:
    return [
        str(doc["docid"]) for doc in _docs(response) if doc.get("docid") is not None
    ]


def _native_error(response: RecordedResponse) -> str | None:
    body = _json(response)
    error = body.get("error") if isinstance(body, dict) else None
    if error is None:
        return None
    if isinstance(error, dict):
        return str(error.get("msg", error))
    return str(error)


def _echoed_page_size(response: RecordedResponse) -> int | None:
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    body = _json(response)
    return isinstance(body, dict) and "nextCursorMark" in body


def _client(credentials: Mapping[str, str]) -> HalClient:
    """Build a HalClient from the host credentials (none are needed)."""
    return HalClient(
        HalSettings(_env_file=None), mailto=credentials.get("MONITOR_MAILTO")
    )


async def _p1_client(context: ProbeContext) -> ClientObservation:
    """DocumentFilters passes unknown keys through as fq clauses."""
    async with _client(context.credentials) as client:
        page = await client.documents.search(
            query=f"docid:{KNOWN_DOCID}",
            filters={"bogusfield_s": "x"},
            page_size=5,
            params={"fl": "docid"},
        )
    return ClientObservation(count=len(page), note="documents.search(bogus fq)")


async def _p3_client(context: ProbeContext) -> ClientObservation:
    """The client clamps the page size to the dialect cap before sending."""
    async with _client(context.credentials) as client:
        page = await client.documents.search(
            query="*:*", page_size=100000, params={"fl": "docid"}
        )
    return ClientObservation(count=len(page), note="documents.search(rows=100000)")


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        record = await client.documents.get(f"hal-{MISSING_DOCID}")
    return ClientObservation(
        count=1, ids=[str(record.docid)], note=f"documents.get(hal-{MISSING_DOCID})"
    )


async def _error_envelope_raw(context: ProbeContext) -> Observation:
    outcome = await context.client.send(
        "hal.error-envelope-200.raw",
        Req(
            url=SEARCH_URL,
            params={"q": "*:*", "cursorMark": "*", "rows": "5", "wt": "json"},
        ),
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    status = outcome.response.status_code
    body = _json(outcome.response)
    error = body.get("error") if isinstance(body, dict) else None
    return Observation(
        reproduced=status == HTTP_OK and error is not None,
        details={"status": status, "error": _native_error(outcome.response)},
    )


async def _rows_ignored_raw(context: ProbeContext) -> Observation:
    outcome = await context.client.send(
        "hal.rows-ignored.raw",
        Req(
            url=SEARCH_URL,
            params={"q": "*:*", "rows": "abc", "fl": "docid", "wt": "json"},
        ),
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    status = outcome.response.status_code
    docs = _docs(outcome.response)
    error = _native_error(outcome.response)
    return Observation(
        reproduced=status == HTTP_OK and len(docs) == DEFAULT_ROWS and error is None,
        details={"status": status, "doc_count": len(docs), "error": error},
    )


async def _unknown_fq_raw(context: ProbeContext) -> Observation:
    poisoned = await context.client.send(
        "hal.unknown-fq-ignored.poisoned",
        Req(
            url=SEARCH_URL,
            params={"q": "*:*", "rows": "0", "fq": "bogusfield_s:x", "wt": "json"},
        ),
    )
    clean = await context.client.send(
        "hal.unknown-fq-ignored.clean",
        Req(url=SEARCH_URL, params={"q": "*:*", "rows": "0", "wt": "json"}),
    )
    if poisoned.response is None or clean.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})

    def _num_found(outcome) -> int | None:
        value = _solr_response(outcome.response).get("numFound")
        return value if isinstance(value, int) else None

    poisoned_found = _num_found(poisoned)
    clean_found = _num_found(clean)
    return Observation(
        reproduced=poisoned_found is not None and poisoned_found == clean_found,
        details={
            "poisoned_status": poisoned.response.status_code,
            "poisoned_num_found": poisoned_found,
            "clean_status": clean.response.status_code,
            "clean_num_found": clean_found,
            "count": poisoned_found,
        },
    )


async def _unknown_fq_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.documents.search(
            query="*:*", filters={"bogusfield_s": "x"}, page_size=1
        )
    return ClientObservation(count=len(page), note="documents.search(bogus fq)")


async def _cursor_sort_raw(context: ProbeContext) -> Observation:
    unsorted = await context.client.send(
        "hal.cursor-requires-sort.unsorted",
        Req(
            url=SEARCH_URL,
            params={"q": "*:*", "cursorMark": "*", "rows": "5", "wt": "json"},
        ),
    )
    sorted_outcome = await context.client.send(
        "hal.cursor-requires-sort.sorted",
        Req(
            url=SEARCH_URL,
            params={
                "q": "*:*",
                "cursorMark": "*",
                "rows": "5",
                "sort": "docid asc",
                "wt": "json",
            },
        ),
    )
    if unsorted.response is None or sorted_outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    unsorted_error = _native_error(unsorted.response)
    sorted_docs = _docs(sorted_outcome.response)
    return Observation(
        reproduced=unsorted_error is not None and len(sorted_docs) > 0,
        details={
            "unsorted_status": unsorted.response.status_code,
            "unsorted_error": unsorted_error,
            "sorted_status": sorted_outcome.response.status_code,
            "sorted_docs": len(sorted_docs),
        },
    )


async def _cursor_sort_client(context: ProbeContext) -> ClientObservation:
    """The client injects the docid asc sort for unsorted cursor requests."""
    async with _client(context.credentials) as client:
        page = await client.documents.search(
            query="*:*", cursor="*", page_size=5, params={"fl": "docid"}
        )
    return ClientObservation(count=len(page), note="documents.search(cursor='*')")


async def _filemain_presence_raw(context: ProbeContext) -> Observation:
    filemain = await context.client.send(
        "hal.filemain-presence-zero.filemain",
        Req(
            url=SEARCH_URL,
            params={
                "q": "*:*",
                "rows": "0",
                "fq": 'fileMain_s:["" TO *]',
                "wt": "json",
            },
        ),
    )
    doi = await context.client.send(
        "hal.filemain-presence-zero.doi",
        Req(
            url=SEARCH_URL,
            params={"q": "*:*", "rows": "0", "fq": 'doiId_s:["" TO *]', "wt": "json"},
        ),
    )
    if filemain.response is None or doi.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})

    def _num_found(outcome) -> int | None:
        value = _solr_response(outcome.response).get("numFound")
        return value if isinstance(value, int) else None

    filemain_found = _num_found(filemain)
    doi_found = _num_found(doi)
    return Observation(
        # An unreadable numFound says nothing about the defect.
        reproduced=(
            None
            if filemain_found is None or doi_found is None
            else filemain_found == 0 and doi_found > 0
        ),
        details={
            "filemain_num_found": filemain_found,
            "doi_num_found": doi_found,
            "count": filemain_found,
        },
    )


async def _default_fl_raw(context: ProbeContext) -> Observation:
    outcome = await context.client.send(
        "hal.default-fl.raw",
        Req(url=SEARCH_URL, params={"q": "*:*", "rows": "1", "wt": "json"}),
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    status = outcome.response.status_code
    docs = _docs(outcome.response)
    allowed = {"docid", "label_s", "uri_s"}
    keys = set(docs[0]) if docs else set()
    return Observation(
        reproduced=status == HTTP_OK and bool(docs) and keys <= allowed,
        details={"status": status, "doc_keys": sorted(keys)},
    )


async def _instance_ignores_q_raw(context: ProbeContext) -> Observation:
    one = await context.client.send(
        "hal.ref-instance-ignores-q.one",
        Req(url=INSTANCE_URL, params={"q": "zzzz", "wt": "json"}),
    )
    other = await context.client.send(
        "hal.ref-instance-ignores-q.other",
        Req(url=INSTANCE_URL, params={"q": "aaaa", "wt": "json"}),
    )
    if one.response is None or other.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    identical = one.response.body == other.response.body and len(one.response.body) > 0
    return Observation(
        reproduced=identical,
        details={
            "status_one": one.response.status_code,
            "status_other": other.response.status_code,
            "size_one": len(one.response.body),
            "size_other": len(other.response.body),
        },
    )


async def _instance_ignores_q_client(context: ProbeContext) -> ClientObservation:
    """The client fetches the full table and matches on the client side."""
    async with _client(context.credentials) as client:
        record = await client.instances.get("zzzz")
    return ClientObservation(count=1, ids=[str(record.id)], note="instances.get(zzzz)")


async def _filemain_rename_raw(context: ProbeContext) -> Observation:
    unfiltered = await context.client.send(
        "hal.filemain-rename.unfiltered",
        Req(url=SEARCH_URL, params={"q": "*:*", "rows": "0", "wt": "json"}),
    )
    old_name = await context.client.send(
        "hal.filemain-rename.old",
        Req(
            url=SEARCH_URL,
            params={"q": "*:*", "rows": "0", "fq": "fileMain:*", "wt": "json"},
        ),
    )
    new_name = await context.client.send(
        "hal.filemain-rename.new",
        Req(
            url=SEARCH_URL,
            params={"q": "*:*", "rows": "0", "fq": "fileMain_s:*", "wt": "json"},
        ),
    )
    if (
        unfiltered.response is None
        or old_name.response is None
        or new_name.response is None
    ):
        return Observation(reproduced=None, details={"problem": "transport_error"})

    def _num_found(outcome) -> int | None:
        value = _solr_response(outcome.response).get("numFound")
        return value if isinstance(value, int) else None

    base_found = _num_found(unfiltered)
    old_found = _num_found(old_name)
    new_found = _num_found(new_name)
    old_error = _native_error(old_name.response)
    # Coded defect: the old name is silently ignored (numFound equals the
    # unfiltered run) while the new name narrows. Live on 2026-12-06 the
    # old name instead answers the 200 error envelope and the new name
    # silently zeroes, so the coded shape no longer reproduces.
    reproduced = (
        base_found is not None
        and old_found == base_found
        and new_found is not None
        and 0 < new_found < base_found
    )
    return Observation(
        reproduced=reproduced,
        details={
            "unfiltered_num_found": base_found,
            "old_name_num_found": old_found,
            "old_name_error": old_error,
            "new_name_num_found": new_found,
        },
    )


async def _versioned_uri_raw(context: ProbeContext) -> Observation:
    versioned = await context.client.send(
        "hal.versioned-uri-miss.versioned",
        Req(
            url=SEARCH_URL,
            params={"q": "hal-03923934v1", "rows": "1", "fl": "docid", "wt": "json"},
        ),
    )
    plain = await context.client.send(
        "hal.versioned-uri-miss.plain",
        Req(
            url=SEARCH_URL,
            params={"q": "hal-03923934", "rows": "1", "fl": "docid", "wt": "json"},
        ),
    )
    uri_s_field = await context.client.send(
        "hal.versioned-uri-miss.uri-s-field",
        Req(
            url=SEARCH_URL,
            params={
                "q": "*:*",
                "fq": "uri_s:*3923934*",
                "rows": "1",
                "fl": "docid",
                "wt": "json",
            },
        ),
    )
    if (
        versioned.response is None
        or plain.response is None
        or uri_s_field.response is None
    ):
        return Observation(reproduced=None, details={"problem": "transport_error"})

    def _num_found(outcome) -> int | None:
        value = _solr_response(outcome.response).get("numFound")
        return value if isinstance(value, int) else None

    versioned_found = _num_found(versioned)
    plain_found = _num_found(plain)
    uri_s_found = _num_found(uri_s_field)
    # Coded defect names uri_s lookups; live on 2026-12-06 the uri_s field
    # is not queryable at all (a wildcard on its own stored value returns
    # numFound 0), so the probe compares the default query field, where
    # the versioned form misses and the unversioned form matches.
    reproduced = (
        None
        if versioned_found is None or plain_found is None
        else versioned_found == 0 and plain_found > 0
    )
    return Observation(
        reproduced=reproduced,
        details={
            "versioned_num_found": versioned_found,
            "plain_num_found": plain_found,
            "uri_s_field_num_found": uri_s_found,
            "count": versioned_found,
        },
    )


async def _versioned_uri_client(context: ProbeContext) -> ClientObservation:
    """The client drops the v<n> suffix when it normalizes a record URL."""
    async with _client(context.credentials) as client:
        record = await client.documents.get("https://hal.science/hal-03923934v1")
    return ClientObservation(
        count=1, ids=[str(record.docid)], note="documents.get(versioned URL)"
    )


BATTERY = ApiBattery(
    api="hal",
    error_convention=ErrorConvention.AD_HOC_BODY,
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
            request=Req(
                url=SEARCH_URL,
                params={
                    "q": f"docid:{KNOWN_DOCID}",
                    "rows": "5",
                    "fq": "bogusfield_s:x",
                    "fl": "docid",
                    "wt": "json",
                },
            ),
            baselines={
                "unfiltered": Req(
                    url=SEARCH_URL,
                    params={
                        "q": f"docid:{KNOWN_DOCID}",
                        "rows": "5",
                        "fl": "docid",
                        "wt": "json",
                    },
                )
            },
            notes="fq is the typed filter parameter; live on 2026-12-06 an "
            "unknown field name silently narrows the result to nothing "
            "(numFound 0), which classifies as a false empty answer.",
            client_call=_p1_client,
            expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=SEARCH_URL,
                params={
                    "q": f"docid:{KNOWN_DOCID}",
                    "rows": "5",
                    "fqq": 'doiId_s:["" TO *]',
                    "fl": "docid",
                    "wt": "json",
                },
            ),
            baselines={
                "unfiltered": Req(
                    url=SEARCH_URL,
                    params={
                        "q": f"docid:{KNOWN_DOCID}",
                        "rows": "5",
                        "fl": "docid",
                        "wt": "json",
                    },
                ),
                "filtered": Req(
                    url=SEARCH_URL,
                    params={
                        "q": f"docid:{KNOWN_DOCID}",
                        "rows": "5",
                        "fq": 'doiId_s:["" TO *]',
                        "fl": "docid",
                        "wt": "json",
                    },
                ),
            },
            notes="The misspelled fqq key is ignored, so the page equals "
            "the unfiltered baseline page.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(
                url=SEARCH_URL,
                params={"q": "*:*", "rows": "100000", "fl": "docid", "wt": "json"},
            ),
            requested_size=100000,
            documented_max=DOCUMENTED_ROWS_MAX,
            notes="Live on 2026-12-06 the route served 10000 documents "
            "(numFound 4.78M) with no echo and no cursor marker.",
            client_call=_p3_client,
            expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(
                url=SEARCH_URL,
                params={
                    "q": "*:*",
                    "start": "99999",
                    "rows": "10",
                    "fl": "docid",
                    "wt": "json",
                },
            ),
            na_reason="HAL documents no paging window: start paging works "
            "far past 10000 and the cursorMark is recommended, not "
            "enforced.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(
                url=SEARCH_URL,
                params={
                    "q": f"docid:{MISSING_DOCID}",
                    "rows": "1",
                    "fl": "docid",
                    "wt": "json",
                },
            ),
            client_call=_p5_client,
            expected_client_outcome=ClientOutcome.CLIENT_RAISED,
            notes=f"docid {MISSING_DOCID} confirmed to match no record live "
            "on 2026-12-06 (numFound 0); HAL has no single-record route, "
            "so the by-ID lookup is the docid search the client's get() "
            "uses, and an empty answer reads as a silent empty lookup.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(
                url=SEARCH_URL,
                params={"q": "*:*", "rows": "1", "fl": "docid", "wt": "json"},
            ),
            notes="Descriptive: quota headers on an ordinary 200.",
        ),
    ],
)


TARGETED = [
    TargetedProbe(
        probe_id="hal.error-envelope-200",
        api="hal",
        item_ids=["hal-02"],
        description="A rejected query (cursorMark without a unique-key "
        "sort) answers HTTP 200 with the error envelope instead of a 4xx "
        "status.",
        expected_upstream_defect='HTTP 200 with {"error": {"msg": ...}} '
        "for a client-input failure.",
        raw=_error_envelope_raw,
        client=None,
    ),
    TargetedProbe(
        probe_id="hal.rows-ignored",
        api="hal",
        item_ids=["hal-05"],
        description="rows=abc is silently ignored and the request answers "
        "the default page size of 30.",
        expected_upstream_defect="The invalid rows value is dropped without "
        "a signal; a caller paging by an assumed page size stores a "
        "fragment.",
        raw=_rows_ignored_raw,
        client=None,
    ),
    TargetedProbe(
        probe_id="hal.unknown-fq-ignored",
        api="hal",
        item_ids=["hal-07"],
        description="Live on 2026-12-06 an unknown fq field name does not "
        "drop out of the query as documented; it silently narrows the "
        "result to numFound 0 instead, a false empty answer with no "
        "error. The coded claim (identical numFound with and without the "
        "clause) did not reproduce.",
        expected_upstream_defect="The unknown fq clause silently changes "
        "the result set (documented as dropped, observed as a silent "
        "zero).",
        raw=_unknown_fq_raw,
        client=_unknown_fq_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
    ),
    TargetedProbe(
        probe_id="hal.cursor-requires-sort",
        api="hal",
        item_ids=["hal-08"],
        description="cursorMark without a sort on the unique key answers "
        "the 200 error envelope; with sort=docid asc the route answers "
        "records.",
        expected_upstream_defect="An undocumented precondition on a "
        "documented feature, signalled only in the 200 error envelope.",
        raw=_cursor_sort_raw,
        client=_cursor_sort_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
    ),
    TargetedProbe(
        probe_id="hal.filemain-presence-zero",
        api="hal",
        item_ids=["hal-09"],
        description="The fileMain_s presence query answers numFound 0 "
        "while the same syntax on doiId_s answers a large count.",
        expected_upstream_defect="Records with deposited files read as file-less.",
        raw=_filemain_presence_raw,
        client=None,
    ),
    TargetedProbe(
        probe_id="hal.default-fl",
        api="hal",
        item_ids=["hal-10"],
        description="With no fl parameter the answer carries only docid, "
        "label_s, and uri_s.",
        expected_upstream_defect="A consumer omitting fl stores three-field "
        "records as the full record.",
        raw=_default_fl_raw,
        client=None,
    ),
    TargetedProbe(
        probe_id="hal.ref-instance-ignores-q",
        api="hal",
        item_ids=["hal-11"],
        description="The /ref/instance route ignores q as well as rows and "
        "start; the answers for different queries are byte-identical.",
        expected_upstream_defect="Every answer carries the full table "
        "whatever the query says.",
        raw=_instance_ignores_q_raw,
        client=_instance_ignores_q_client,
        expected_client_outcome=ClientOutcome.CLIENT_RAISED,
    ),
    TargetedProbe(
        probe_id="hal.filemain-rename",
        api="hal",
        item_ids=["hal-15"],
        description="The main deposited file is exposed as fileMain_s. "
        "The coded shape (old fileMain name silently ignored, new name "
        "narrows) did not reproduce on 2026-12-06: the old name now "
        "answers the 200 error envelope and the new name silently "
        "zeroes like any unknown field.",
        expected_upstream_defect="Consumers filtering on the documented "
        "older name silently lose the filter.",
        raw=_filemain_rename_raw,
        client=None,
    ),
    TargetedProbe(
        probe_id="hal.versioned-uri-miss",
        api="hal",
        item_ids=["hal-16"],
        description="The versioned record URL hal-03923934v1 misses on "
        "the default query field while the unversioned hal-03923934 "
        "matches the record. The coded uri_s lookup is no longer the "
        "right instrument: the uri_s field answers numFound 0 for every "
        "form, including its own stored value.",
        expected_upstream_defect="A version-specific URL reads as no such record.",
        raw=_versioned_uri_raw,
        client=_versioned_uri_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
    ),
]
