"""Export adapters that map Dataverse datasets onto :class:`ExportRecord`."""

from typing import Any

from bibliofabric.export.record import ExportAuthor, ExportRecord, WorkType, as_record

from .models import Dataset, DatasetVersion, SearchResult


def _doi(value: str | None) -> str | None:
    """Normalize one persistent id (``doi:10.5072/...``) to a bare DOI."""
    if not value:
        return None
    if not value.lower().startswith("doi:"):
        return None
    return value.split(":", 1)[1].lower()


def _dataset_doi(dataset: Dataset) -> str | None:
    """The DOI from the identifier parts (``doi``, ``10.7910``, ``/``)."""
    if dataset.protocol == "doi" and dataset.identifier:
        if dataset.authority and dataset.separator:
            return f"{dataset.authority}{dataset.separator}{dataset.identifier}".lower()
        return None
    return _doi(dataset.identifier)


def _raw(version: DatasetVersion | None, name: str) -> Any:
    """The raw value of one citation-metadata field, when present."""
    if version is None or version.metadata_blocks is None:
        return None
    block = version.metadata_blocks.get("citation")
    if block is None:
        return None
    for field in block.fields:
        if field.type_name == name:
            return field.value
    return None


def _scalar(version: DatasetVersion | None, name: str) -> str | None:
    """The first value of one citation-metadata field, as a string."""
    value = _raw(version, name)
    if isinstance(value, list):
        value = value[0] if value else None
    if isinstance(value, dict):
        value = value.get("value")
    return (
        str(value)
        if value is not None and not isinstance(value, (list, dict))
        else None
    )


def _labeled(version: DatasetVersion | None, name: str, key: str) -> tuple[str, ...]:
    """The values of one repeatable field of named parts (``authorName``)."""
    value = _raw(version, name)
    if isinstance(value, dict):
        value = [value]
    if not isinstance(value, list):
        return ()
    names = []
    for item in value:
        if isinstance(item, dict) and isinstance(item.get(key), dict):
            inner = item[key].get("value")
            if inner is not None:
                names.append(str(inner))
    return tuple(names)


def _year(value: str | None) -> int | None:
    """The four digit year at the start of a Dataverse date string."""
    return int(value[:4]) if value and value[:4].isdigit() else None


@as_record.register
def _(work: Dataset) -> ExportRecord:
    """Map one Dataverse dataset to an export record through its latest version."""
    version = work.latest_version
    return ExportRecord(
        title=_scalar(version, "title"),
        type="dataset",
        authors=tuple(
            ExportAuthor(name=name)
            for name in _labeled(version, "author", "authorName")
        ),
        year=_year(
            (version.publication_date if version else None) or work.publication_date
        ),
        date=(version.publication_date if version else None) or work.publication_date,
        publisher=work.publisher,
        doi=_dataset_doi(work),
        url=work.persistent_url,
        abstract=_scalar(version, "dsDescription"),
        license=version.license.name if version and version.license else None,
        keywords=_labeled(version, "keyword", "keywordValue"),
        source="dataverse",
        source_id=work.identifier,
    )


@as_record.register
def _(work: DatasetVersion) -> ExportRecord:
    """Map one Dataverse dataset version to an export record."""
    return ExportRecord(
        title=_scalar(work, "title"),
        type="dataset",
        authors=tuple(
            ExportAuthor(name=name) for name in _labeled(work, "author", "authorName")
        ),
        year=_year(work.publication_date or work.distribution_date),
        date=work.publication_date or work.distribution_date,
        doi=_doi(work.dataset_persistent_id),
        abstract=_scalar(work, "dsDescription"),
        license=work.license.name if work.license else None,
        keywords=_labeled(work, "keyword", "keywordValue"),
        source="dataverse",
        source_id=work.dataset_persistent_id,
    )


@as_record.register
def _(work: SearchResult) -> ExportRecord:
    """Map one Dataverse search hit; datasets map fully, other types stay minimal."""
    work_type: WorkType = "dataset" if work.type == "dataset" else "other"
    return ExportRecord(
        title=work.name,
        type=work_type,
        authors=tuple(ExportAuthor(name=name) for name in work.authors if name),
        year=_year(work.published_at),
        date=work.published_at,
        publisher=work.publisher,
        doi=_doi(work.global_id),
        url=work.url,
        abstract=work.description,
        keywords=tuple(work.subjects),
        source="dataverse",
        source_id=work.identifier,
    )
