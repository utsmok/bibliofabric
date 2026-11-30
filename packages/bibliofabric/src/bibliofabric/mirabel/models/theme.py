"""The Mir@bel subject taxonomy and its per-journal answers."""

from pydantic import BaseModel, ConfigDict

from bibliofabric import SafeList, SafeStr

from .titre import Titre


class Theme(BaseModel):
    """One node of the Mir@bel taxonomy.

    ``parentid`` is ``0`` for the root of the tree and the parent theme id
    otherwise. ``/themes`` answers the whole ordered tree.
    """

    id: int | None = None
    parentid: int | None = None
    nom: SafeStr | None = None

    model_config = ConfigDict(extra="allow")


class ThemeParRevue(BaseModel):
    """The themes of one journal inside a ``/themes/grappe/{id}`` answer.

    ``titreids`` is present only when the journal carries titles with
    themes of their own.
    """

    revueid: int | None = None
    titreids: list[int] | None = None
    themes: SafeList[Theme] = []

    model_config = ConfigDict(extra="allow")


class Revue(BaseModel):
    """The answer of ``/revues/{id}``.

    A "revue" is the publication history of one journal; ``titres`` lists
    its titles, most recent first, and each carries the full title record.
    """

    id: int | None = None
    dermodif: int | None = None
    derverif: int | None = None
    titres: SafeList[Titre] = []

    model_config = ConfigDict(extra="allow")

    @property
    def latest_titre(self) -> Titre | None:
        """The most recent title of the journal, or ``None``."""
        return self.titres[0] if self.titres else None


__all__ = ["Revue", "Theme", "ThemeParRevue"]
