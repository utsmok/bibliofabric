"""Reader for one downloaded OpenAPC release archive.

Every OpenAPC release on Zenodo packs a snapshot of the whole
``openapc-de`` repository into one zip file named
``OpenAPC/openapc-de-<version>.zip``. The repository snapshot sits below a
single top-level directory named after the release commit
(``OpenAPC-openapc-de-<commit>/``), and the CSV files live under its
``data`` directory. :class:`ReleaseArchive` resolves the five harvest CSVs
inside such a zip and reads them one file at a time, so memory use is
bounded by the largest single file (``apc_de.csv`` is about 65 MB) and
row iteration stays flat.
"""

import csv
import io
import zipfile
from collections.abc import Iterator
from pathlib import Path
from typing import Self

from bibliofabric.exceptions import APIError, ConfigurationError

from .dialect import DATA_DIR, RELEASE_FILES
from .models import OpenapcRelease


def _rows(handle: io.TextIOBase) -> Iterator[dict[str, str]]:
    """Yield one dict per CSV row, keyed by the header cells.

    The keys are the column names as OpenAPC writes them (``institution``,
    ``period``, ``euro``, ...). Every value is a string; an empty cell is
    ``""`` and OpenAPC's missing-value marker is ``"NA"``, so nothing is
    cleaned or coerced here. A row shorter than the header gets empty
    strings for its missing cells, and cells past the header are dropped.
    An empty file yields nothing.
    """
    reader = csv.reader(handle)
    header = next(reader, None)
    if header is None:
        return
    width = len(header)
    for cells in reader:
        padded = cells + [""] * (width - len(cells)) if len(cells) < width else cells
        yield dict(zip(header, padded[:width], strict=True))


class ReleaseArchive:
    """One downloaded OpenAPC release zip, opened for reading.

    The five harvest CSVs are resolved when the archive opens: an archive
    that misses one of them, or holds more than one candidate member, raises
    :class:`bibliofabric.exceptions.APIError` immediately. ``release`` is
    the :class:`bibliofabric.openapc.OpenapcRelease` the archive was
    downloaded for, when known, so a caller can carry the version that
    produced the bytes alongside them.

    The archive reads one member at a time; :meth:`file_bytes` holds the
    bytes of one CSV in memory and :meth:`iter_rows` streams a CSV row by
    row. The instance holds an open ``zipfile.ZipFile``; close it, or use
    it as a context manager.
    """

    def __init__(
        self, archive: Path | str, release: OpenapcRelease | None = None
    ) -> None:
        """Open the zip at ``archive`` and resolve the five CSV members."""
        self._path = Path(archive)
        self._release = release
        self._zip = zipfile.ZipFile(self._path)
        self._members = self._resolve_members()

    def _resolve_members(self) -> dict[str, str]:
        """Map every entity to the single matching member of the archive.

        With one top-level directory (the repository snapshot) the member
        must sit at ``<snapshot>/data/<path>``; without one, the ``data/``
        path is matched as a suffix so nested layouts still resolve.
        """
        names = [name for name in self._zip.namelist() if not name.endswith("/")]
        if not names:
            raise APIError("The release archive holds no files.", body={"members": []})
        roots = {name.split("/", 1)[0] for name in names}
        prefix = f"{next(iter(roots))}/{DATA_DIR}/" if len(roots) == 1 else None
        members: dict[str, str] = {}
        missing: list[str] = []
        for entity, relative in RELEASE_FILES.items():
            if prefix is not None:
                candidates = [name for name in names if name == f"{prefix}{relative}"]
            else:
                candidates = [
                    name for name in names if name.endswith(f"/{DATA_DIR}/{relative}")
                ]
            if len(candidates) == 1:
                members[entity] = candidates[0]
            else:
                missing.append(relative)
        if missing:
            if prefix is not None:
                data_files = sorted(name for name in names if name.startswith(prefix))
            else:
                data_files = sorted(name for name in names if f"/{DATA_DIR}/" in name)
            raise APIError(
                "The release archive holds no unique member for "
                f"{', '.join(missing)} (expected under {DATA_DIR}/).",
                body={"missing": missing, "data_files": data_files},
            )
        return members

    @property
    def path(self) -> Path:
        """The path of the downloaded archive."""
        return self._path

    @property
    def release(self) -> OpenapcRelease | None:
        """The release the archive was downloaded for, when known."""
        return self._release

    @property
    def version(self) -> str | None:
        """The release version tag (``v5.17.1-0-0``), when known."""
        return self._release.version if self._release is not None else None

    def member_name(self, entity: str) -> str:
        """Return the archive member name of one entity's CSV file.

        Raises:
            ConfigurationError: ``entity`` is not one of the names in
                :data:`bibliofabric.openapc.RELEASE_FILES`.
        """
        if entity not in RELEASE_FILES:
            raise ConfigurationError(
                f"entity must be one of {sorted(RELEASE_FILES)}, got {entity!r}."
            )
        return self._members[entity]

    def file_bytes(self, entity: str) -> bytes:
        """Return the raw bytes of one entity's CSV file.

        Only the requested member is decompressed, so the bytes of one file
        (``apc_de.csv`` is about 65 MB) bound the memory use.
        """
        return self._zip.read(self.member_name(entity))

    def iter_rows(self, entity: str) -> Iterator[dict[str, str]]:
        """Yield one dict per row of one entity's CSV file.

        The file is decompressed and parsed row by row, so memory use stays
        flat regardless of the file size. The archive must stay open for as
        long as the iterator is in use.
        """
        with (
            self._zip.open(self.member_name(entity)) as raw,
            io.TextIOWrapper(raw, encoding="utf-8-sig", newline="") as handle,
        ):
            yield from _rows(handle)

    def close(self) -> None:
        """Close the underlying zip file."""
        self._zip.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()


__all__ = ["ReleaseArchive"]
