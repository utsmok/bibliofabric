"""Read ROR data dumps (zip archives from Zenodo) without loading them whole.

A dump zip holds the organization records as a top-level JSON array, plus
CSV files with the same records. ROR v1 zips carry two JSON members, a
schema v1 file and a ``*_schema_v2.json`` file;
:func:`iter_dump_records` reads the schema v2 member when one is present.
It streams the member record by record, so a dump of 150,000 records never
sits in memory at once. Use :func:`index_external_ids` to build lookup
tables from the records you need.
"""

import json
import zipfile
from collections.abc import Iterable, Iterator
from io import TextIOBase, TextIOWrapper
from pathlib import Path

from bibliofabric import validate_model
from bibliofabric.exceptions import ConfigurationError

from .models import Organization

#: Characters read from the zip member per iteration.
_CHUNK_SIZE = 1 << 20

#: Whitespace skipped between the tokens of the record array.
_WHITESPACE = frozenset(" \t\r\n")


def iter_dump_records(zip_path: Path | str) -> Iterator[Organization]:
    """Yield every organization record of a downloaded dump zip.

    Args:
        zip_path: Path to a ``ror-data`` zip as downloaded from Zenodo.

    Raises:
        ConfigurationError: The zip has no ``.json`` member, or holds
            several without a ``*_schema_v2.json`` one; or the member is
            not a JSON array, holds a record without the comma before the
            next one, a stray ``[`` between records, or it ends before the
            closing ``]`` of the array (which covers a member cut off in
            the middle of a record).
    """
    with (
        zipfile.ZipFile(zip_path) as archive,
        archive.open(_json_member(archive, zip_path)) as raw,
    ):
        yield from _iter_json_array(TextIOWrapper(raw, encoding="utf-8"))


def _json_member(archive: zipfile.ZipFile, zip_path: Path | str) -> str:
    """Return the record member of a dump zip.

    ROR v1 zips hold a schema v1 and a ``*_schema_v2.json`` member, so the
    schema v2 name wins whenever it is present. A zip with exactly one
    ``.json`` member reads that one.
    """
    names = [name for name in archive.namelist() if name.endswith(".json")]
    if not names:
        raise ConfigurationError(f"{zip_path} contains no .json member.")
    schema_v2 = sorted(name for name in names if name.endswith("_schema_v2.json"))
    if schema_v2:
        return schema_v2[0]
    if len(names) == 1:
        return names[0]
    raise ConfigurationError(
        f"{zip_path} holds {len(names)} .json members and none ends in _schema_v2.json."
    )


def index_external_ids(
    records: Iterable[Organization],
    id_type: str,
) -> dict[str, list[Organization]]:
    """Group records by every ``external_ids.all`` value of one ``id_type``.

    Keys are compacted (whitespace and hyphens removed, lowercased), so an
    ISNI typed as ``0000-0004-0399-8953`` finds the record that stores
    ``0000 0004 0399 8953``. Each key maps to the records carrying it, in
    dump order.
    """
    index: dict[str, list[Organization]] = {}
    for record in records:
        for value in record.external_ids_of_type(id_type):
            index.setdefault(_compact_id(value), []).append(record)
    return index


def compact_external_id(value: str) -> str:
    """Return ``value`` in the key form :func:`index_external_ids` uses."""
    return _compact_id(value)


def _iter_json_array(text: TextIOBase) -> Iterator[Organization]:
    """Yield the elements of a top-level JSON array read from ``text``.

    The array must close with ``]`` before the text ends, and two records
    must be separated by exactly one comma, so a truncated or concatenated
    dump raises instead of yielding the records it managed to read.

    Raises:
        ConfigurationError: The member is not a JSON array, has content
            outside the brackets, misses a comma between records, or ends
            before the closing ``]``.
    """
    decoder = json.JSONDecoder()
    buffer = ""
    opened = False
    closed = False
    expect_separator = False
    while True:
        chunk = text.read(_CHUNK_SIZE)
        buffer += chunk
        position = 0
        while True:
            length = len(buffer)
            while position < length and buffer[position] in _WHITESPACE:
                position += 1
            if position >= length:
                break
            char = buffer[position]
            if not opened:
                if char != "[":
                    raise ConfigurationError("Dump member is not a JSON array.")
                opened = True
                position += 1
            elif closed:
                raise ConfigurationError(
                    f"Dump member continues after the closing ']': {char!r}."
                )
            elif char == "]":
                closed = True
                position += 1
            elif expect_separator:
                if char != ",":
                    raise ConfigurationError(
                        f"Expected ',' or ']' between dump records, got {char!r}."
                    )
                expect_separator = False
                position += 1
            elif char == "[":
                raise ConfigurationError(
                    "Expected a JSON object as dump record, got '['."
                )
            else:
                try:
                    record, end = decoder.raw_decode(buffer, position)
                except json.JSONDecodeError as error:
                    if chunk:
                        break  # the record continues in the next chunk
                    raise ConfigurationError(
                        f"Dump member is truncated or invalid JSON: {error}"
                    ) from error
                yield validate_model(Organization, record)
                position = end
                expect_separator = True
        buffer = buffer[position:]
        if not chunk:
            break
    if not opened:
        raise ConfigurationError("Dump member is not a JSON array.")
    if not closed:
        raise ConfigurationError(
            "Dump member ends before the closing ']' of the JSON array."
        )


def _compact_id(value: str) -> str:
    """Drop whitespace and hyphens and lowercase, so every ISNI spelling
    (``0000 0004 0399 8953``, ``0000-0004-0399-8953``, ``0000000403998953``)
    shares one key."""
    return "".join(value.split()).replace("-", "").lower()


__all__ = [
    "compact_external_id",
    "index_external_ids",
    "iter_dump_records",
]
