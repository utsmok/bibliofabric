"""Pure helpers for MeSH resource identifiers."""

from urllib.parse import urlsplit

from bibliofabric.exceptions import ConfigurationError

#: Prefix of every MeSH resource URI (the RDF subject namespace).
URI_PREFIX = "http://id.nlm.nih.gov/mesh/"


def normalize_mesh_id(id: str) -> str:
    """Return the bare MeSH id of ``id``.

    Accepts the bare accession (``"D000001"``), the full resource URI
    (``"http://id.nlm.nih.gov/mesh/D000001"``), and both with a format
    suffix (``"D000001.json"``). Raises :class:`ConfigurationError` for
    anything else.
    """
    text = str(id).strip()
    if not text:
        raise ConfigurationError("A MeSH id must be non-empty.")
    if "://" in text:
        parsed = urlsplit(text)
        if parsed.query or parsed.fragment:
            raise ConfigurationError(f"{id!r} is not a MeSH id the client recognizes.")
        path = parsed.path.rstrip("/")
        text = path.rsplit("/", 1)[-1]
    if any(ch in text for ch in "/?#"):
        raise ConfigurationError(f"{id!r} is not a MeSH id the client recognizes.")
    if text.endswith((".json", ".rdf", ".html", ".n3", ".ttl")):
        text = text.rsplit(".", 1)[0]
    if not text or not text[0].isalnum():
        raise ConfigurationError(f"{id!r} is not a MeSH id the client recognizes.")
    return text


__all__ = ["URI_PREFIX", "normalize_mesh_id"]
