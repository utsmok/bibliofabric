"""Read the S3 ListObjectsV2 answer and the ``s3://`` URLs of the manifests.

The Open Data bucket is a plain S3 bucket. Its listings are XML that the
standard library parses, and its manifests point at objects with
``s3://pmc-oa-opendata/<key>?md5=<hex>`` URLs.
"""

from dataclasses import dataclass
from urllib.parse import parse_qs, unquote, urlsplit
from xml.etree.ElementTree import Element

from bibliofabric.exceptions import APIError, ConfigurationError

from .dialect import OPENDATA_BUCKET, S3_XML_NAMESPACE
from .models import ObjectInfo

_LIST_RESULT = f"{{{S3_XML_NAMESPACE}}}ListBucketResult"


@dataclass(frozen=True, slots=True)
class ListObjectsPage:
    """One page of a ListObjectsV2 answer."""

    prefixes: tuple[str, ...]
    """Common prefixes (``PMC11370360.1/``) when the request had a delimiter."""

    objects: tuple[ObjectInfo, ...]
    """The objects of the page, in key order."""

    is_truncated: bool
    next_continuation_token: str | None
    """The token that fetches the next page, ``None`` on the last page."""


def parse_list_objects(root: Element) -> ListObjectsPage:
    """Return the page that a ``ListBucketResult`` element describes.

    Raises:
        APIError: The element is not a ``ListBucketResult``.
    """
    if root.tag != _LIST_RESULT:
        raise APIError(f"Expected a ListBucketResult element, got {root.tag!r}.")
    prefixes: list[str] = []
    objects: list[ObjectInfo] = []
    is_truncated = False
    token: str | None = None
    for child in root:
        name = _local(child.tag)
        if name == "CommonPrefixes":
            prefixes.extend(
                item.text
                for item in child
                if _local(item.tag) == "Prefix" and item.text
            )
        elif name == "Contents":
            objects.append(ObjectInfo.model_validate(_object_fields(child)))
        elif name == "IsTruncated":
            is_truncated = (_text_value(child) or "").strip().lower() == "true"
        elif name == "NextContinuationToken":
            token = _text_value(child)
    return ListObjectsPage(
        prefixes=tuple(prefixes),
        objects=tuple(objects),
        is_truncated=is_truncated,
        next_continuation_token=token if is_truncated else None,
    )


def _object_fields(contents: Element) -> dict[str, str]:
    """Return the children of one ``Contents`` element as a flat mapping."""
    return {_local(child.tag): child.text or "" for child in contents}


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _text_value(element: Element) -> str | None:
    text = element.text
    return text.strip() if text is not None else None


def split_object_source(source: str) -> tuple[str, str | None]:
    """Return the object key and the md5 that ``source`` names.

    ``source`` is a manifest URL (``s3://pmc-oa-opendata/PMC1.1/a.jpg?md5=``),
    a bare key (``PMC1.1/PMC1.1.pdf``), or a key with its md5 parameter.

    Raises:
        ConfigurationError: The URL names another bucket, or the key is empty.
    """
    text = source.strip()
    if text.startswith("s3://"):
        parts = urlsplit(text)
        if parts.netloc != OPENDATA_BUCKET:
            raise ConfigurationError(
                f"{source!r} is not an object of the {OPENDATA_BUCKET} bucket."
            )
        key = unquote(parts.path.lstrip("/"))
        query = parts.query
    else:
        key, _, query = text.partition("?")
        key = unquote(key)
    if not key or key.startswith("/"):
        raise ConfigurationError(f"{source!r} names no object key.")
    values = parse_qs(query).get("md5")
    md5 = values[0].lower() if values else None
    return key, md5


def version_prefix(number: str, version: int) -> str:
    """Return the folder prefix of one article version (``PMC11370360.2/``)."""
    return f"PMC{number}.{version}/"


def versions_prefix(number: str) -> str:
    """Return the prefix that matches every version of a PMCID (``PMC11370360.``)."""
    return f"PMC{number}."


def metadata_key(number: str, version: int) -> str:
    """Return the key of an article version's manifest (``metadata/PMC1.1.json``)."""
    return f"metadata/PMC{number}.{version}.json"


__all__ = [
    "ListObjectsPage",
    "metadata_key",
    "parse_list_objects",
    "split_object_source",
    "version_prefix",
    "versions_prefix",
]
