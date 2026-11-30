"""Pure helpers for MeSH resource identifiers."""

from urllib.parse import urlsplit

#: Prefix of every MeSH resource URI (the RDF subject namespace).
URI_PREFIX = "http://id.nlm.nih.gov/mesh/"


def normalize_mesh_id(id: str) -> str:
    """Return the bare MeSH id of ``id``.

    Accepts the bare accession (``"D000001"``), the full resource URI
    (``"http://id.nlm.nih.gov/mesh/D000001"``), and both with a format
    suffix (``"D000001.json"``). Raises :class:`ValueError` for anything
    else.
    """
    text = str(id).strip()
    if not text:
        raise ValueError("A MeSH id must be non-empty.")
    if "://" in text:
        path = urlsplit(text).path.rstrip("/")
        text = path.rsplit("/", 1)[-1]
    if text.endswith((".json", ".rdf", ".html", ".n3", ".ttl")):
        text = text.rsplit(".", 1)[0]
    if not text or not text[0].isalnum():
        raise ValueError(f"{id!r} is not a MeSH id the client recognizes.")
    return text


__all__ = ["URI_PREFIX", "normalize_mesh_id"]
