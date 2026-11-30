"""Read the nightly JUFO dump zip (``massa.json.zip``) without loading it whole.

The dump is one JSON array of every publication channel, served at
``https://jufo-rest.csc.fi/v1.1/massa.json.zip`` and rebuilt once a
night. :func:`iter_dump_records` streams the array from the zip member,
so memory use stays flat no matter how much the corpus grows.
"""

import json
import zipfile
from collections.abc import Iterator
from io import TextIOBase, TextIOWrapper
from pathlib import Path
from typing import BinaryIO

from bibliofabric import validate_model
from bibliofabric.exceptions import ConfigurationError

from .models import Channel

#: Characters read from the zip member per iteration.
_CHUNK_SIZE = 1 << 20

#: Whitespace skipped between the tokens of the record array.
_WHITESPACE = frozenset(" \t\r\n")


def iter_dump_records(source: Path | str | BinaryIO) -> Iterator[Channel]:
    """Yield every channel record of a downloaded dump zip.

    Args:
        source: Path of a ``massa.json.zip`` file as downloaded from
            ``https://jufo-rest.csc.fi/v1.1/massa.json.zip``, or an open
            binary file object holding it.

    Raises:
        ConfigurationError: The zip has no ``.json`` member or holds
            several; or the member is not a JSON array, has content
            outside the brackets, misses a comma between records, a
            stray ``[`` between records, or ends before the closing
            ``]`` of the array (which covers a member cut off in the
            middle of a record).
    """
    if isinstance(source, (Path, str)):
        label = str(source)
    else:
        label = str(getattr(source, "name", "") or "the dump file")
    with zipfile.ZipFile(source) as archive:
        names = [name for name in archive.namelist() if name.endswith(".json")]
        if not names:
            raise ConfigurationError(f"{label} contains no .json member.")
        if len(names) > 1:
            raise ConfigurationError(f"{label} holds {len(names)} .json members.")
        with archive.open(names[0]) as raw:
            yield from _iter_json_array(TextIOWrapper(raw, encoding="utf-8"))


def _iter_json_array(text: TextIOBase) -> Iterator[Channel]:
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
                yield validate_model(Channel, record)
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


__all__ = ["iter_dump_records"]
