"""The online-access records of Mir@bel.

An "acces" describes how one journal or title is reachable online through a
resource (Cairn.info, OpenEdition, the journal site, and so on).
"""

from pydantic import BaseModel, ConfigDict

from bibliofabric import SafeList, SafeStr


class Collection(BaseModel):
    """One collection of a resource that carries the access."""

    id: int | None = None
    nom: SafeStr | None = None

    model_config = ConfigDict(extra="allow")


class Acces(BaseModel):
    """One online-access declaration.

    ``datedebut`` and ``datefin`` hold years or partial dates (``2002``,
    ``2015-01``, ``2015-01-31``). ``diffusion`` is one of ``libre``,
    ``restreint``, ``abonné``. ``nodebut`` and ``nofin`` are the first and
    last known issue numbers, ``None`` when unknown. ``url_proxy`` and
    ``identifiantpartenaire`` only appear when the query carried a partner
    key.
    """

    id: int | None = None
    revueid: int | None = None
    titreid: int | None = None
    ressource: SafeStr | None = None
    ressourceid: int | None = None
    ressourcesigle: SafeStr | None = None
    contenu: SafeStr | None = None
    diffusion: SafeStr | None = None
    datedebut: SafeStr | None = None
    datefin: SafeStr | None = None
    dateinfo: SafeStr | None = None
    embargoinfo: SafeStr | None = None
    lacunaire: bool | None = None
    selection: bool | None = None
    numerodebut: SafeStr | None = None
    numerofin: SafeStr | None = None
    nodebut: int | None = None
    nofin: int | None = None
    voldebut: int | None = None
    volfin: int | None = None
    url: SafeStr | None = None
    urlproxy: SafeStr | None = None
    dernumurl: SafeStr | None = None
    rssurl: SafeStr | None = None
    mailurl: SafeStr | None = None
    identifiantpartenaire: SafeStr | None = None
    issn: SafeList[str] = []
    collections: SafeList[Collection] = []

    model_config = ConfigDict(extra="allow")


class AccesChanges(BaseModel):
    """The answer of ``/mes/acces/changes``.

    ``creations`` and ``modifications`` carry full access records;
    ``suppressions`` carries the ids of the removed ones.
    """

    creations: SafeList[Acces] = []
    modifications: SafeList[Acces] = []
    suppressions: SafeList[int] = []

    model_config = ConfigDict(extra="allow")


__all__ = ["Acces", "AccesChanges", "Collection"]
