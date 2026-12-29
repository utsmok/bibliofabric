"""Check which credentials are set and whether every client reaches its API.

``python -m bibliofabric.doctor`` lists the client of every subpackage with
its settings prefix and credentials. ``--live`` sends a request for each
client and adds the outcome to the table.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from functools import reduce
from http import HTTPStatus
from importlib import import_module
from pathlib import Path
from typing import Any, get_args, get_type_hints

from pydantic import SecretStr, ValidationError as SettingsValidationError

from ._async.client import BaseApiClient
from .config import BaseApiSettings, resolve_settings
from .exceptions import (
    APIError,
    AuthError,
    BibliofabricError,
    ConfigurationError,
    NetworkError,
    QuotaExhaustedError,
    RateLimitError,
    ValidationError,
)
from .wanfang import WanfangClient, WanfangSettings

_SECRET_HINTS = ("key", "token", "secret", "password")

#: How many probes run at the same time.
CONCURRENCY = 8

#: The probe of each client: the attribute of the client that holds the
#: resource, the name of the method, and the keyword arguments. The attribute
#: is ``None`` for a method of the client itself, and it may contain dots for
#: a nested resource, like ``v3.awards``.
PROBES: dict[str, tuple[str | None, str, dict[str, Any]]] = {
    "arxiv": ("query", "search", {"query": "all:electron", "page_size": 1}),
    "base": ("documents", "search", {"query": "dctitle:quantum", "page_size": 1}),
    "clinicaltrials": ("studies", "search", {"query": "cancer", "page_size": 1}),
    "core": ("works", "search", {"query": "test", "page_size": 1}),
    "crossref": ("works", "search", {"query": "machine learning", "page_size": 1}),
    "datacite": ("dois", "search", {"page_size": 1}),
    "dataverse": ("search", "search", {"query": "replication", "page_size": 1}),
    "dblp": ("publications", "search", {"query": "knowledge graphs", "page_size": 1}),
    "doab": ("works", "search", {"query": "open access monographs", "page_size": 1}),
    "doaj": ("articles", "search", {"query": "open access", "page_size": 1}),
    "doi": (None, "agency", {"doi": "10.1038/nature12373"}),
    "dryad": ("datasets", "search", {"query": "climate data", "page_size": 1}),
    "dspace": ("items", "find", {"value": "1721.1/179826"}),
    "europepmc": ("articles", "search", {"query": "CRISPR", "page_size": 1}),
    "figshare": ("articles", "search", {"query": "data", "page_size": 1}),
    "gleif": ("lei_records", "search", {"page_size": 1}),
    "hal": ("documents", "search", {"query": "test", "page_size": 1}),
    "hkdir": ("journals", "get", {"id": "478900"}),
    "icite": ("pubs", "get", {"id": "22897185"}),
    "identifiersdotorg": ("namespaces", "search", {"page_size": 1}),
    "inspirehep": ("literature", "search", {"query": "electron", "page_size": 1}),
    "internetarchivescholar": (
        "releases",
        "by_doi",
        {"doi": "10.1371/journal.pone.0000308"},
    ),
    "issn": ("records", "search", {"query": "0028-0836"}),
    "jct": ("agreements", "list", {}),
    "jufo": ("journals", "search", {"query": "journal"}),
    "lobidgnd": (
        "authorities",
        "search",
        {"query": "preferredName:Twain", "page_size": 1},
    ),
    "mesh": ("lookup", "descriptors", {"label": "asthma"}),
    "mendeleydata": ("datasets", "get", {"id": "10.17632/2ysyhzww6t"}),
    "mirabel": ("editeurs", "get", {"id": 64}),
    "nasads": ("records", "search", {"query": "electron", "page_size": 1}),
    "nihreporter": ("projects", "search", {"page_size": 1}),
    "nsfawards": ("awards", "search", {"query": "cell", "page_size": 1}),
    "nssd": ("works", "search", {"query": "数字治理", "page_size": 1}),
    "oaforward": ("agreements", "list", {}),
    "oapen": ("works", "search", {"query": "open access monographs", "page_size": 1}),
    "ols": (None, "search", {"q": "diabetes", "rows": 1}),
    "openaire": ("research_products", "search", {"query": "quantum", "page_size": 1}),
    "openalex": (
        "works",
        "search",
        {"query": "printed biofabrication", "page_size": 1},
    ),
    "openapc": ("releases", "list", {"page_size": 1}),
    "opencitations": (
        "index",
        "citation_count",
        {"id": "doi:10.1038/nature12373"},
    ),
    "openlibrary": ("works", "search", {"query": "dune", "page_size": 1}),
    "openpolicyfinder": ("journals", "search", {"page_size": 1}),
    "openstax": ("books", "search", {"query": "physics", "page_size": 1}),
    "opentextbooklibrary": ("textbooks", "search", {"query": "linear algebra"}),
    "orcid": ("records", "get", {"id": "0000-0002-1825-0097"}),
    "osfpreprints": ("preprints", "search", {"page_size": 1}),
    "pangaea": ("datasets", "get", {"id": "10.1594/PANGAEA.962980"}),
    "pmc": ("articles", "get", {"id": "PMC7611378"}),
    "pubmed": ("ids", "search", {"query": "mRNA vaccine", "page_size": 1}),
    "pubtator": ("documents", "search", {"query": "alzheimer", "page": 1}),
    "raid": ("raids", "search", {"query": "coral reef", "page_size": 1}),
    "re3data": ("repositories", "search", {"query": "test"}),
    "ror": ("organizations", "search", {"query": "Utrecht University"}),
    "rxiv": ("details", "by_doi", {"doi": "10.1101/339747"}),
    "semanticscholar": ("papers", "search", {"query": "malaria", "page_size": 1}),
    "sciencedatabank": ("datasets", "resolve", {"doi": "10.57760/sciencedb.018bv"}),
    "signposting": (None, "resolve_doi", {"doi": "10.34894/SRSB8I"}),
    "softwareheritage": ("origins", "search", {"query": "hylang", "page_size": 1}),
    "thoth": ("books", "search", {"filter": "climate", "limit": 1}),
    "ukrigtr": ("v3.awards", "search", {"query": "catalysis", "page_size": 1}),
    "viaf": ("clusters", "search", {"query": "austen", "page_size": 1}),
    "wanfang": ("works", "search", {"query": "数字治理", "page_size": 1}),
    "wikidata": ("entities", "search", {"query": "tolkien", "page_size": 1}),
    "yiigle": ("works", "search", {"query": "全科医学", "page_size": 1}),
    "zenodo": ("records", "search", {"query": "open access", "page_size": 1}),
}

_COLUMNS = (
    "client",
    "class",
    "settings prefix",
    "credentials",
    "status",
    "milliseconds",
    "detail",
)


@dataclass(frozen=True)
class Client:
    """One client of the package and the settings class it reads."""

    module: str
    cls: type[Any]
    settings: type[BaseApiSettings]

    @property
    def prefix(self) -> str:
        """The environment prefix of the settings class."""
        return str(self.settings.model_config.get("env_prefix", ""))


@dataclass
class Result:
    """One row of the report."""

    client: str
    cls: str
    prefix: str
    credentials: dict[str, bool]
    #: The values of the credentials that are set, kept only to redact them.
    secrets: tuple[str, ...]
    status: str = ""
    milliseconds: int = 0
    detail: str = ""
    #: Why the settings of this client do not validate; empty when they do.
    problem: str = ""

    def as_dict(self, *, live: bool) -> dict[str, Any]:
        """The row as a JSON object, with the live columns only when ``live``."""
        row: dict[str, Any] = {
            "client": self.client,
            "class": self.cls,
            "prefix": self.prefix,
            "credentials": self.credentials,
        }
        if self.problem:
            row["problem"] = self.problem
        if live:
            row.update(
                status=self.status, milliseconds=self.milliseconds, detail=self.detail
            )
        return row

    def cells(self, *, live: bool) -> list[str]:
        """The row as table cells, with the live columns only when ``live``."""
        credentials = ", ".join(
            f"{name} {'set' if is_set else 'unset'}"
            for name, is_set in self.credentials.items()
        )
        shown = self.problem or credentials or "none"
        cells = [self.client, self.cls, self.prefix, shown]
        if live:
            cells += [self.status, str(self.milliseconds), self.detail]
        return cells


def client_modules() -> list[str]:
    """Return the client subpackages in alphabetical order.

    A client subpackage is a directory of the package with an ``_async/client.py``.
    """
    package = Path(__file__).parent
    return sorted(
        path.parent.parent.name for path in package.glob("*/_async/client.py")
    )


def find_client_class(module: str) -> type[Any]:
    """Return the client class that ``bibliofabric.<module>`` exports.

    The class subclasses ``BaseApiClient`` or, like ``openapc``, at least
    offers ``aclose``. A class defined in the module's own ``_async/client.py``
    wins over a re-export.
    """
    package = import_module(f"bibliofabric.{module}")
    candidates = [
        value
        for name, value in vars(package).items()
        if name.endswith("Client")
        and not name.endswith("SyncClient")
        and isinstance(value, type)
        and value is not BaseApiClient
        and (
            issubclass(value, BaseApiClient) or callable(getattr(value, "aclose", None))
        )
    ]
    if not candidates:
        raise LookupError(f"bibliofabric.{module} exports no client class")
    candidates.sort(
        key=lambda cls: not cls.__module__.endswith(f"{module}._async.client")
    )
    return candidates[0]


def _without_none(annotation: Any) -> Any:
    """Return ``X`` for an ``X | None`` annotation, else the annotation."""
    args = [arg for arg in get_args(annotation) if arg is not type(None)]
    return args[0] if len(args) == 1 else annotation


def settings_class(client: type[Any]) -> type[BaseApiSettings]:
    """Return the settings class that the ``settings`` parameter of ``client`` takes."""
    annotation = _without_none(get_type_hints(client.__init__).get("settings"))
    if not isinstance(annotation, type) or not issubclass(annotation, BaseApiSettings):
        msg = f"{client.__name__} takes no settings class"
        raise LookupError(msg)
    return annotation


def describe(module: str) -> Client:
    """Return the client class and settings class of one subpackage."""
    cls = find_client_class(module)
    return Client(module, cls, settings_class(cls))


def credential_values(settings: BaseApiSettings) -> dict[str, str | None]:
    """Map each credential of a settings instance to its environment variable and value.

    A credential is a field typed ``SecretStr``, or one whose name contains
    a secret hint (``key``, ``token``, ``secret``, ``password``) and does not
    end in ``_url``. The value is ``None`` when the variable is unset or blank.
    """
    prefix = str(settings.model_config.get("env_prefix", ""))
    values: dict[str, str | None] = {}
    for name, field in type(settings).model_fields.items():
        inner = _without_none(field.annotation)
        typed_secret = isinstance(inner, type) and issubclass(inner, SecretStr)
        named_secret = not name.endswith("_url") and any(
            hint in name.lower() for hint in _SECRET_HINTS
        )
        if not (typed_secret or named_secret):
            continue
        value = getattr(settings, name)
        if isinstance(value, SecretStr):
            value = value.get_secret_value()
        values[f"{prefix}{name}".upper()] = (value or "").strip() or None
    return values


def report(clients: list[Client]) -> list[Result]:
    """Build the static rows.

    Each row shows the credentials that the client reads from the environment
    and from ``.env``.
    """
    results = []
    for client in clients:
        try:
            values = credential_values(client.settings())
        except SettingsValidationError as error:
            # One invalid value in the environment or in ``.env`` must not
            # hide the other clients, so the row shows the reason instead.
            values, problem = {}, f"invalid: {' '.join(str(error).split())}"
        else:
            problem = ""
        results.append(
            Result(
                client=client.module,
                cls=client.cls.__name__,
                prefix=client.prefix,
                credentials={name: value is not None for name, value in values.items()},
                secrets=tuple(value for value in values.values() if value is not None),
                problem=problem,
            )
        )
    return results


def _build_wanfang(settings: WanfangSettings) -> WanfangClient:
    """Build the Wanfang client, which needs its key before the first request.

    The client raises a plain ``ValueError`` without a key. The doctor
    raises a ``ConfigurationError`` instead, its class for a missing
    credential, and sends nothing.
    """
    key = settings.api_key.get_secret_value().strip() if settings.api_key else ""
    if not key:
        raise ConfigurationError("Wanfang needs WANFANG_API_KEY; keyless calls fail.")
    return WanfangClient(settings, api_key=key)


#: Clients that cannot be built with ``Client()`` from the environment.
_CONSTRUCTORS: dict[str, Callable[[Any], Any]] = {"wanfang": _build_wanfang}


def build_client(client: Client) -> Any:
    """Build a client the way a user does.

    The settings come from the environment and ``.env``, with retries off and
    a timeout of 15 seconds.
    """
    settings = resolve_settings(
        client.settings(), client.settings, max_retries=0, timeout=15.0
    )
    return _CONSTRUCTORS.get(client.module, client.cls)(settings)


def probe_method(instance: Any, resource: str | None, method: str) -> Any:
    """Return ``method`` on ``resource`` of a built client, or on the client when ``resource`` is ``None``."""
    target = reduce(getattr, resource.split("."), instance) if resource else instance
    return getattr(target, method)


def classify(error: Exception) -> str:
    """Map an exception raised by a probe to its status."""
    for kind, status in (
        (ConfigurationError, "not-configured"),
        (AuthError, "auth"),
        (RateLimitError, "rate-limit"),
        (QuotaExhaustedError, "quota"),
        (NetworkError, "network"),
        (TimeoutError, "network"),
    ):
        if isinstance(error, kind):
            return status
    if isinstance(error, ValidationError):
        return "changed"
    if isinstance(error, APIError):
        code = error.status_code
        # An unwrapper raises a plain APIError for a success body with the wrong shape.
        if (
            type(error) is APIError
            and code is not None
            and code < HTTPStatus.BAD_REQUEST
        ):
            return "changed"
        if code is not None and code >= HTTPStatus.INTERNAL_SERVER_ERROR:
            return "upstream"
        return "rejected"
    return "error"


def _redact(text: str, secrets: tuple[str, ...]) -> str:
    for secret in secrets:
        text = text.replace(secret, "***")
    return text


async def _probe_one(
    client: Client,
    result: Result,
    factory: Callable[[Client], Any],
    gate: asyncio.Semaphore,
) -> None:
    async with gate:
        if result.problem:
            result.status = "not-configured"
            result.detail = result.problem
            return
        started = time.perf_counter()
        try:
            instance = factory(client)
            try:
                resource, method, kwargs = PROBES[client.module]
                await probe_method(instance, resource, method)(**kwargs)
            finally:
                await instance.aclose()
        except Exception as error:
            result.status = classify(error)
            message = (
                str(error)
                if isinstance(error, BibliofabricError)
                else f"{type(error).__name__}: {error}"
            )
            result.detail = _redact(" ".join(message.split()), result.secrets)
        else:
            result.status = "ok"
        result.milliseconds = round((time.perf_counter() - started) * 1000)


async def probe_all(
    clients: list[Client], results: list[Result], factory: Callable[[Client], Any]
) -> None:
    """Run the probe of every client, ``CONCURRENCY`` at a time.

    The run fills the live columns of the results.
    """
    gate = asyncio.Semaphore(CONCURRENCY)
    await asyncio.gather(
        *(
            _probe_one(client, result, factory, gate)
            for client, result in zip(clients, results, strict=True)
        )
    )


def _table(results: list[Result], *, live: bool) -> str:
    lines = [list(_COLUMNS if live else _COLUMNS[:4])]
    lines += [result.cells(live=live) for result in results]
    widths = [max(len(cell) for cell in column) for column in zip(*lines, strict=True)]
    rows = [
        "  ".join(
            f"{cell:<{width}}" for cell, width in zip(line, widths, strict=True)
        ).rstrip()
        for line in lines
    ]
    return "\n".join([rows[0], "-" * len(rows[0]), *rows[1:]])


def main(
    argv: list[str] | None = None, *, factory: Callable[[Client], Any] = build_client
) -> int:
    """Run the command and return its exit code."""
    parser = argparse.ArgumentParser(
        prog="python -m bibliofabric.doctor",
        description=(
            "Report which credentials every client has, and with --live whether "
            "a small request works for each client."
        ),
    )
    parser.add_argument(
        "--live", action="store_true", help="send a request to each client"
    )
    parser.add_argument(
        "--only",
        metavar="MODULES",
        help="comma-separated client modules to check, for example openalex,crossref",
    )
    parser.add_argument(
        "--json", action="store_true", help="print a JSON array, not a table"
    )
    args = parser.parse_args(argv)
    modules = client_modules()
    if args.only:
        wanted = [name.strip() for name in args.only.split(",")]
        if unknown := [name for name in wanted if name not in modules]:
            parser.error(f"unknown client: {', '.join(unknown)}")
        modules = [module for module in modules if module in wanted]
    clients = [describe(module) for module in modules]
    results = report(clients)
    if args.live:
        asyncio.run(probe_all(clients, results, factory))
    if args.json:
        print(
            json.dumps([result.as_dict(live=args.live) for result in results], indent=2)
        )
    else:
        print(_table(results, live=args.live))
    return int(args.live and any(result.status != "ok" for result in results))


if __name__ == "__main__":
    sys.exit(main())
