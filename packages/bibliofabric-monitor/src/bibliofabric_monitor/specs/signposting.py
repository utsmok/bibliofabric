"""The Signposting battery and targeted probes.

The profile resolves one URL (a DOI or a landing page) to signposting
links carried in the HTTP Link header, following redirects. There is no
paging and no count, so the battery exercises P5 on a nonexistent DOI and
describes P6 on a resolving DOI; P1 to P4 have no parameters to abuse.
Errors arrive with HTTP statuses, so the convention is HTTP_STATUS.
Metadata is not CC0, so body excerpts stay off.
"""

import re
from collections.abc import Mapping

from bibliofabric.signposting import SignpostingClient
from bibliofabric.signposting.config import SignpostingSettings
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
#: HTTP status of the AWS WAF challenge.
HTTP_ACCEPTED = 202

DOI_RESOLVER = "https://doi.org"

#: A syntactically valid DOI that resolves to nothing (checked live 2026-12-06).
MISSING_DOI = "10.9999/does-not-exist"

#: A Harvard Dataverse DOI whose landing page answers behind AWS WAF.
WAF_DOI = "10.7910/DVN/27221"

#: A Springer article whose signposting lives in HTML link elements.
SPRINGER_DOI = "10.1007/s00114-024-01897-6"

#: The WAF challenge header and its value.
WAF_HEADER = "x-amzn-waf-action"
WAF_CHALLENGE = "challenge"

#: An HTML link element with a rel attribute.
_LINK_RE = re.compile(r'<link[^>]+rel="([^"]+)"[^>]+href="([^"]+)"')


def _count(response: RecordedResponse) -> int | None:
    return None


def _ids(response: RecordedResponse) -> list[str]:
    return []


def _native_error(response: RecordedResponse) -> str | None:
    """Errors arrive with HTTP statuses; there is no in-body error field."""
    return None


def _echoed_page_size(response: RecordedResponse) -> int | None:
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    return False


def _client(credentials: Mapping[str, str]) -> SignpostingClient:
    return SignpostingClient(SignpostingSettings(_env_file=None))


def _link_header_urls(response: RecordedResponse) -> list[str]:
    """Collect the URLs of rel-typed entries of the Link header."""
    links: list[str] = []
    for header_value in response.headers.values():
        if header_value.lower() == "none":
            continue
        for entry in header_value.split(","):
            parts = entry.split(";")
            if any(part.strip().startswith('rel="') for part in parts[1:]):
                url = parts[0].strip()
                if url.startswith("<") and url.endswith(">"):
                    links.append(url[1:-1])
    return links


async def _waf_head_raw(context: ProbeContext) -> Observation:
    """HEAD the dataverse landing page: 202 challenge, no Link header."""
    resolve = await context.client.send(
        "signposting.waf-head.raw-resolve",
        Req(url=f"{DOI_RESOLVER}/{WAF_DOI}"),
    )
    location = resolve.response.headers.get("location") if resolve.response else None
    if not location:
        return Observation(
            reproduced=None,
            details={
                "problem": "no_location",
                "status": resolve.response.status_code if resolve.response else None,
            },
        )
    head = await context.client.send(
        "signposting.waf-head.raw-head", Req(url=location, method="HEAD")
    )
    if head.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    response = head.response
    waf_action = response.headers.get(WAF_HEADER)
    link_urls = _link_header_urls(response)
    reproduced = (
        response.status_code == HTTP_ACCEPTED
        and waf_action == WAF_CHALLENGE
        and not link_urls
    )
    return Observation(
        reproduced=reproduced,
        details={
            "status": response.status_code,
            "waf_action": waf_action,
            "link_urls": link_urls,
            "landing_page": location,
        },
    )


async def _waf_head_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        result = await client.resolve_doi(WAF_DOI)
    return ClientObservation(
        count=len(result.link_urls),
        ids=list(result.link_urls)[:5],
        note=f"resolve_doi({WAF_DOI!r}); the challenge answers as an empty link set",
    )


async def _html_signposting_raw(context: ProbeContext) -> Observation:
    """Follow the DOI to the Springer landing page; header vs HTML links."""
    response: RecordedResponse | None = None
    url = f"{DOI_RESOLVER}/{SPRINGER_DOI}"
    for hop in range(4):
        outcome = await context.client.send(
            f"signposting.html-signposting.raw-hop{hop}", Req(url=url)
        )
        response = outcome.response
        if response is None:
            return Observation(reproduced=None, details={"problem": "transport_error"})
        location = response.headers.get("location")
        if response.status_code in (301, 302, 303, 307, 308) and location:
            url = location
            continue
        break
    assert response is not None
    header_urls = _link_header_urls(response)
    html_rels = [
        f"{match.group(1)} -> {match.group(2)}"
        for match in _LINK_RE.finditer(response.text())
    ]
    reproduced = not header_urls
    return Observation(
        reproduced=reproduced,
        details={
            "final_url": url,
            "status": response.status_code,
            "header_link_urls": header_urls,
            "html_link_rels": html_rels[:10],
        },
    )


async def _html_signposting_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        result = await client.resolve_doi(SPRINGER_DOI)
    return ClientObservation(
        count=len(result.link_urls),
        ids=list(result.link_urls)[:5],
        note=f"resolve_doi({SPRINGER_DOI!r}); header-only reader",
    )


BATTERY = ApiBattery(
    api="signposting",
    error_convention=ErrorConvention.HTTP_STATUS,
    count=_count,
    ids=_ids,
    native_error=_native_error,
    echoed_page_size=_echoed_page_size,
    has_next_link=_has_next_link,
    auth=None,
    min_interval=1.0,
    license_allows_excerpt=False,
    follow_redirects=True,
    cases=[
        BatteryCase(
            probe=Probe.P1,
            request=Req(url=DOI_RESOLVER),
            na_reason="The profile resolves one fixed URL and takes no "
            "typed filter or parameter values, so there is no invalid value "
            "to send.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(url=DOI_RESOLVER),
            na_reason="The profile has no query parameters whose key could "
            "be misspelled.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(url=DOI_RESOLVER),
            na_reason="The profile has no page-size parameter and answers "
            "one link set, not a list.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(url=DOI_RESOLVER),
            na_reason="The profile has no paging and no documented record window.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{DOI_RESOLVER}/{MISSING_DOI}"),
            notes="Syntactically valid nonexistent DOI on the resolver; "
            "live check answered 404, so the miss is loud.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(url=f"{DOI_RESOLVER}/{WAF_DOI}"),
            notes="Descriptive: which quota headers a resolving DOI carries.",
        ),
    ],
)

TARGETED = [
    TargetedProbe(
        probe_id="signposting.waf-head",
        api="signposting",
        item_ids=["signposting-02"],
        description=(
            "AWS WAF on Harvard Dataverse answers an automated HEAD of the "
            "landing page with HTTP 202, an x-amzn-waf-action: challenge "
            "header, and no Link header."
        ),
        expected_upstream_defect=(
            "The challenge is a 2xx status with no signposting, so a "
            "status-only consumer stores 'no signposting' for a page that "
            "has links."
        ),
        raw=_waf_head_raw,
        client=_waf_head_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
    ),
    TargetedProbe(
        probe_id="signposting.html-signposting",
        api="signposting",
        item_ids=["signposting-05"],
        description=(
            "The Springer article landing page answers 200 with no rel-typed "
            "entries in the HTTP Link header and no HTML link rel elements "
            "either, so any header-contract reader yields an empty result."
        ),
        expected_upstream_defect=(
            "Signposting is absent from the header contract, so a "
            "header-only consumer silently records an empty result."
        ),
        raw=_html_signposting_raw,
        client=_html_signposting_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
    ),
]
