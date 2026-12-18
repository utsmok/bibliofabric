"""Fail-closed secret guard: scan a run directory before it is published.

The workflow calls :func:`scan_directory` after a run and before anything
is uploaded or pushed; the runner calls it at the end of every local
``run`` too. Every secret value present in the environment (and its
URL-encoded and base64 variants) is searched in every file, including
gz-compressed raw bodies decompressed for the scan. Any hit means the
run directory must be deleted and the job failed without publishing.

Contact addresses (``*_MAILTO``) are scanned like secrets, with one
allowlist: the polite pool requires them in the ``User-Agent`` request
header, so that header is excluded from the scan of ``requests.jsonl``.
A mailto value anywhere else is a hit.

The guard reports file paths and byte offsets only, never secret values.
"""

import base64
import gzip
import json
import urllib.parse
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

#: Values shorter than this are too generic to scan for without a flood
#: of false positives; real credentials are longer.
MIN_SECRET_LENGTH = 8

#: How many hits the error message lists before "and N more".
MAX_LISTED_HITS = 20

#: The only header whose values may carry a contact address.
USER_AGENT_HEADER = "user-agent"


@dataclass(frozen=True)
class SecretHit:
    """One occurrence of one secret value inside the scanned tree."""

    name: str
    path: str
    offset: int

    def describe(self) -> str:
        """Return a report line that carries no secret material."""
        return f"{self.name} found in {self.path} at byte offset {self.offset}"


class SecretLeakError(RuntimeError):
    """Raised when a run directory contains a credential value.

    The message names the file and the credential name, never the value.
    """

    def __init__(self, hits: list[SecretHit]) -> None:
        lines = [hit.describe() for hit in hits[:MAX_LISTED_HITS]]
        if len(hits) > MAX_LISTED_HITS:
            lines.append(f"... and {len(hits) - MAX_LISTED_HITS} more hits")
        super().__init__(
            "credential value found in the run directory; delete it and"
            " do not publish:\n" + "\n".join(lines)
        )
        self.hits = hits


def collect_secret_values(env: Mapping[str, str]) -> dict[str, list[str]]:
    """Return scan strings per secret name: raw, URL-encoded, and base64.

    Contact addresses (``*_MAILTO``) are included; they may appear only
    in a ``User-Agent`` header (see :func:`scan_directory`). Empty and
    short values stay out.
    """
    collected: dict[str, list[str]] = {}
    for name in sorted(env):
        value = env[name]
        if not value or len(value) < MIN_SECRET_LENGTH:
            continue
        variants = [value]
        for encoded in (
            urllib.parse.quote(value, safe=""),
            urllib.parse.quote(value, safe="-_.~"),
            base64.b64encode(value.encode("utf-8")).decode("ascii"),
        ):
            if encoded not in variants:
                variants.append(encoded)
        collected[name] = variants
    return collected


def _requests_rows_without_user_agent(path: Path) -> bytes:
    """Return requests.jsonl content with every User-Agent value removed.

    The polite pool requires the contact address there, so that one
    header is excluded from the scan.
    """
    cleaned: list[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        headers = row.get("request_headers")
        if isinstance(headers, dict):
            for name in list(headers):
                if name.lower() == USER_AGENT_HEADER:
                    del headers[name]
        cleaned.append(json.dumps(row, ensure_ascii=False))
    return "\n".join(cleaned).encode("utf-8")


def _file_bytes(path: Path) -> bytes:
    """Return the scannable content of one file.

    gz bodies are decompressed, and requests.jsonl loses its
    User-Agent header values (the mailto allowlist).
    """
    if path.name == "requests.jsonl":
        try:
            return _requests_rows_without_user_agent(path)
        except (ValueError, OSError):
            return path.read_bytes()
    data = path.read_bytes()
    if path.suffix == ".gz":
        try:
            return gzip.decompress(data)
        except OSError:
            return data
    return data


def scan_directory(run_dir: Path, env: Mapping[str, str]) -> list[SecretHit]:
    """Scan every file under ``run_dir`` for every secret value in ``env``."""
    secrets = collect_secret_values(env)
    hits: list[SecretHit] = []
    if not secrets:
        return hits
    for path in sorted(p for p in run_dir.rglob("*") if p.is_file()):
        data = _file_bytes(path)
        for name, variants in secrets.items():
            for variant in variants:
                needle = variant.encode("utf-8")
                start = 0
                while True:
                    offset = data.find(needle, start)
                    if offset < 0:
                        break
                    hits.append(
                        SecretHit(
                            name=name,
                            path=str(path.relative_to(run_dir)),
                            offset=offset,
                        )
                    )
                    start = offset + len(needle)
    return hits


def scan_text(text: str, env: Mapping[str, str]) -> list[SecretHit]:
    """Scan one text payload (a log chunk, an excerpt) for secret values."""
    secrets = collect_secret_values(env)
    hits: list[SecretHit] = []
    for name, variants in secrets.items():
        for variant in variants:
            start = 0
            while True:
                offset = text.find(variant, start)
                if offset < 0:
                    break
                hits.append(SecretHit(name=name, path="<text>", offset=offset))
                start = offset + len(variant)
    return hits
