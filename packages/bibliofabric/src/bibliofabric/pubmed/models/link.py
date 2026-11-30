"""Pydantic models of ``elink.fcgi`` answers (JSON)."""

from pydantic import BaseModel, ConfigDict


class LinkSetDb(BaseModel):
    """One group of linked uids inside a link set."""

    model_config = ConfigDict(extra="allow")

    dbto: str | None = None
    """The database the linked uids belong to."""
    linkname: str | None = None
    """The name of the upstream link, for example ``pubmed_pmc``."""
    links: list[str] | None = None
    """The linked uids."""


class LinkSet(BaseModel):
    """The links of one input uid."""

    model_config = ConfigDict(extra="allow")

    dbfrom: str | None = None
    """The database the input uid belongs to."""
    ids: list[str] | None = None
    """The input uid this link set describes."""
    linksetdbs: list[LinkSetDb] | None = None
    """The groups of linked uids, one per ``dbto`` and link name."""
    error: str | None = None
    """The upstream error message when the link set could not be built."""


class LinkProvider(BaseModel):
    """The provider behind one linkout URL."""

    model_config = ConfigDict(extra="allow")

    name: str | None = None
    nameabbr: str | None = None
    id: str | None = None


class LinkUrl(BaseModel):
    """One provider URL of an article (a ``prlinks`` answer entry)."""

    model_config = ConfigDict(extra="allow")

    value: str | None = None
    """The URL itself."""
    iconurl: str | None = None
    categories: list[str] | None = None
    attributes: list[str] | None = None
    provider: LinkProvider | None = None


class IdUrlSet(BaseModel):
    """The provider URLs of one input uid."""

    model_config = ConfigDict(extra="allow")

    id: str | None = None
    """The input uid this set describes."""
    objurls: list[LinkUrl] | None = None
    """The provider URLs for the uid."""


__all__ = ["IdUrlSet", "LinkProvider", "LinkSet", "LinkSetDb", "LinkUrl"]
