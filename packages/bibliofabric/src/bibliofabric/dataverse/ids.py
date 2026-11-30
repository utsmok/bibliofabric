"""Normalization of Dataverse identifiers found in the wild.

Dataverse addresses datasets and files either by their numeric database
id (``46625``) or by their persistent id (``doi:10.7910/DVN/27221``,
``hdl:1902.1/12345``). The API routes spell the two forms differently:
the numeric id travels in the path, the persistent id behind the literal
``:persistentId`` path segment in the ``persistentId`` query parameter.
Collections are addressed by alias (``harvard``) or database id.
"""

from urllib.parse import SplitResult, urlsplit

from bibliofabric.exceptions import ConfigurationError

from .dialect import VERSION_SPECIFIERS

_DOI_HOSTS = frozenset({"doi.org", "www.doi.org", "dx.doi.org"})
_HANDLE_HOSTS = frozenset({"hdl.handle.net", "www.hdl.handle.net"})

#: Persistent id schemes the client recognizes in the path segment forms.
_PID_SCHEMES = ("doi:", "hdl:")


def _pid_from_url(text: str, url: SplitResult) -> str | None:
    """Return the ``doi:``/``hdl:`` persistent id behind a resolver URL."""
    del text
    host = (url.hostname or "").lower()
    path = url.path.strip("/")
    if host in _DOI_HOSTS and path:
        return f"doi:{path}"
    if host in _HANDLE_HOSTS and path:
        return f"hdl:{path}"
    return None


def _persistent_id(text: str) -> str:
    """Return the normalized persistent id behind ``text``.

    Accepts ``doi:``/``hdl:`` strings and their resolver URLs. Anything
    else raises.
    """
    lowered = text.lower()
    if lowered.startswith(_PID_SCHEMES):
        return text
    if "://" in text:
        pid = _pid_from_url(text, urlsplit(text))
        if pid is not None:
            return pid
    raise ConfigurationError(
        f"{text!r} is not a Dataverse persistent id (expected 'doi:...' or "
        "'hdl:...', or their resolver URLs)."
    )


def is_persistent_id(value: str) -> bool:
    """Return whether ``value`` reads as a ``doi:``/``hdl:`` persistent id.

    Resolver URLs count too, so callers can pass a ``doi.org`` link
    anywhere a persistent id is expected.
    """
    text = value.strip()
    if "://" in text:
        url = urlsplit(text)
        return (url.hostname or "").lower() in _DOI_HOSTS | _HANDLE_HOSTS
    return text.lower().startswith(_PID_SCHEMES)


def normalize_persistent_id(value: str) -> str:
    """Return the normalized ``doi:``/``hdl:`` persistent id behind ``value``.

    Accepts the scheme-string spellings and their resolver URLs.

    Raises:
        ConfigurationError: the value is neither scheme string nor a
            resolver URL of those schemes.
    """
    return _persistent_id(str(value).strip())


def normalize_dataset_id(value: str | int) -> str:
    """Return the bare numeric dataset id behind ``value``.

    Accepts the database id only; a dataset persistent id has its own
    route spelling (``:persistentId`` plus query parameter), so a ``doi:``
    value here would address the wrong route.

    Raises:
        ConfigurationError: the value is not a numeric id.
    """
    text = str(value).strip()
    if not text.isdigit():
        raise ConfigurationError(
            f"{text!r} is not a numeric Dataverse dataset id. Pass the "
            "persistent id to the persistent-id variants instead."
        )
    return text


def normalize_file_id(value: str | int) -> str:
    """Return the bare numeric file id behind ``value``.

    Raises:
        ConfigurationError: the value is not a numeric id.
    """
    text = str(value).strip()
    if not text.isdigit():
        raise ConfigurationError(
            f"{text!r} is not a numeric Dataverse file id. Pass the "
            "persistent id to the persistent-id variants instead."
        )
    return text


def normalize_dataverse_alias(value: str | int) -> str:
    """Return the bare alias or database id of a Dataverse collection.

    Accepts the bare value (``harvard``), a collection URL
    (``https://dataverse.harvard.edu/dataverse/SEE_Precursors``), and the
    special ``:root`` spelling that the API documents for the root
    collection of an installation.

    Raises:
        ConfigurationError: the value is empty or carries a ``/`` beyond
            a URL.
    """
    text = str(value).strip()
    if "://" in text:
        url = urlsplit(text)
        parts = [part for part in url.path.split("/") if part]
        if parts and parts[-1] != "dataverse" and "dataverse" in parts:
            text = parts[parts.index("dataverse") + 1]
        elif parts:
            text = parts[-1]
        else:
            raise ConfigurationError(f"{value!r} carries no Dataverse alias.")
    if not text or "/" in text:
        raise ConfigurationError(
            f"{value!r} is not a Dataverse collection alias or id."
        )
    return text


def normalize_dataset_version(value: str) -> str:
    """Return one dataset version specifier.

    Accepts numeric versions (``1.0``, ``2``) and the special specifiers
    ``:latest``, ``:draft``, and ``:latest-published``. URL-quoting a
    specifier would corrupt the route, so the check happens before any
    request.

    Raises:
        ConfigurationError: the value is empty, carries a ``/``, or is
            neither numeric nor one of the special specifiers.
    """
    text = value.strip()
    if text in VERSION_SPECIFIERS:
        return text
    if not text or "/" in text or not text.replace(".", "", 1).isdigit():
        raise ConfigurationError(
            f"{value!r} is not a dataset version (a number such as 1.0, "
            f"or one of {sorted(VERSION_SPECIFIERS)})."
        )
    return text


__all__ = [
    "is_persistent_id",
    "normalize_dataverse_alias",
    "normalize_dataset_id",
    "normalize_dataset_version",
    "normalize_file_id",
    "normalize_persistent_id",
]
