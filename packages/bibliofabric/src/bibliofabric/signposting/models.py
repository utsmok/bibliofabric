"""Pydantic models of signposting answers: typed links, link sets, resolve results."""

from pydantic import BaseModel, ConfigDict, Field, model_validator


class SignpostingLink(BaseModel):
    """One typed link with its RFC 8288 target attributes.

    ``media_type`` carries the wire ``type`` attribute, the MIME type of the
    target resource. ``profile`` carries the ``profile`` attribute, a URI
    that narrows the format beyond the MIME type. ``anchor`` carries the
    explicit link context when the link declares one; links without it are
    anchored at the resource that emitted them. Unknown attributes (for
    example ``title`` or ``datetime``) are absorbed through ``extra="allow"``.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    href: str
    rel: str
    media_type: str | None = Field(default=None, alias="type")
    profile: str | None = None
    anchor: str | None = None


class _LinksView(BaseModel):
    """Shared ``links`` list with one property per signposting relation."""

    links: list[SignpostingLink] = Field(default_factory=list)

    def by_rel(self, rel: str) -> list[SignpostingLink]:
        """Return every link whose relation type equals ``rel``."""
        return [link for link in self.links if link.rel == rel]

    @property
    def cite_as(self) -> list[SignpostingLink]:
        """Every link with the ``cite-as`` relation type."""
        return self.by_rel("cite-as")

    @property
    def authors(self) -> list[SignpostingLink]:
        """Every link with the ``author`` relation type."""
        return self.by_rel("author")

    @property
    def describedby(self) -> list[SignpostingLink]:
        """Every link with the ``describedby`` relation type."""
        return self.by_rel("describedby")

    @property
    def describes(self) -> list[SignpostingLink]:
        """Every link with the ``describes`` relation type."""
        return self.by_rel("describes")

    @property
    def licenses(self) -> list[SignpostingLink]:
        """Every link with the ``license`` relation type."""
        return self.by_rel("license")

    @property
    def items(self) -> list[SignpostingLink]:
        """Every link with the ``item`` relation type."""
        return self.by_rel("item")

    @property
    def collections(self) -> list[SignpostingLink]:
        """Every link with the ``collection`` relation type."""
        return self.by_rel("collection")

    @property
    def types(self) -> list[SignpostingLink]:
        """Every link with the ``type`` relation type."""
        return self.by_rel("type")

    @property
    def linkset_links(self) -> list[SignpostingLink]:
        """Every link with the ``linkset`` relation type."""
        return self.by_rel("linkset")


class SignpostingLinksetGroup(_LinksView):
    """Every link of a link set that shares one anchor (link context).

    Parsed from one link context object of an ``application/linkset+json``
    document or from the links that share an ``anchor`` in an
    ``application/linkset`` document. ``anchor`` is ``None`` for a group
    whose context defaults to the URI of the link set document itself.
    """

    anchor: str | None = None

    @model_validator(mode="before")
    @classmethod
    def _collect_links(cls, data: object) -> object:
        """Turn the wire relation members into one ``links`` list.

        A link context object of an ``application/linkset+json`` document
        holds ``anchor`` and one member per relation type, whose value is a
        list of link target objects. Dataverse sends some relations (for
        example ``license``) as a single object instead of a list, so both
        shapes are accepted. Targets that are not objects, or that carry no
        ``href``, are dropped.
        """
        if not isinstance(data, dict):
            return data
        if "links" in data and set(data).issubset({"anchor", "links"}):
            return data
        links: list[dict[str, object]] = []
        for key, value in data.items():
            if key == "anchor":
                continue
            targets = value if isinstance(value, list) else [value]
            links.extend(
                {"rel": key, **target}
                for target in targets
                if isinstance(target, dict) and target.get("href")
            )
        return {"anchor": data.get("anchor"), "links": links}


class SignpostingLinkset(BaseModel):
    """A link set document (RFC 9264) with one group per anchor.

    ``extra="allow"`` keeps members an RFC 9264 extension profile adds.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    groups: list[SignpostingLinksetGroup] = Field(default_factory=list, alias="linkset")


class SignpostingResult(_LinksView):
    """The signposting of one landing page.

    ``url`` is the landing page: the URL of the response whose ``Link``
    header was parsed, after following redirects. ``status`` is that
    response's HTTP status code. ``links`` lists every parsed link in order.
    ``link_urls`` maps each relation type to the URL of its first link, the
    plain ``bibliofabric.paging.parse_link_header`` mapping. ``linkset`` is
    set when the client followed the landing page's ``linkset`` link.
    """

    url: str
    status: int
    link_urls: dict[str, str] = Field(default_factory=dict)
    linkset: SignpostingLinkset | None = None

    @property
    def linkset_url(self) -> str | None:
        """The URL of the landing page's first ``linkset`` link, or ``None``."""
        return self.link_urls.get("linkset")
