"""Reader for the NSF award export files (one zipped JSON file per award)."""

import json
import zipfile
from collections.abc import Iterator
from pathlib import Path

from bibliofabric import ValidationError, validate_model

from .models import ExportAward


def iter_export_awards(path: Path | str) -> Iterator[ExportAward]:
    """Yield the award records of a downloaded export file.

    Each fiscal-year export is a zip with one JSON file per award. The
    reader walks the zip entries in their stored order, so memory use stays
    flat on the multi-hundred-MB files. A record that fails validation
    raises :class:`bibliofabric.ValidationError` with the raw record
    attached.
    """
    archive = zipfile.ZipFile(Path(path))
    with archive:
        for info in archive.infolist():
            name = info.filename
            if (
                info.is_dir()
                or name.endswith("/")
                or not name.lower().endswith(".json")
            ):
                continue
            with archive.open(info) as handle:
                try:
                    record = json.load(handle)
                except ValueError as error:
                    raise ValidationError(
                        f"Export entry {name} is not valid JSON.",
                        raw=None,
                        error=error,
                        model_name="ExportAward",
                    ) from error
                yield validate_model(ExportAward, record)


__all__ = ["iter_export_awards"]
