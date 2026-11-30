"""The publisher record of Mir@bel and its detail answer."""

from pydantic import BaseModel, ConfigDict

from bibliofabric import SafeList, SafeStr

from .titre import EditeurTitre


class Editeur(BaseModel):
    """A Mir@bel publisher.

    ``nom`` carries the name without its leading article, which lives in
    ``prefixe``. ``identifiants`` holds ``[key, value]`` pairs such as
    ``["idref", "029524989"]`` or ``["ror", "02fe4k4n2"]``.
    """

    id: int | None = None
    nom: SafeStr | None = None
    prefixe: SafeStr | None = None
    role: SafeStr | None = None
    pays: SafeStr | None = None
    paysalpha2: SafeStr | None = None
    url: SafeStr | None = None
    url_mirabel: SafeStr | None = None
    identifiants: SafeList[SafeList[str]] = []
    liens: SafeList[str] = []

    model_config = ConfigDict(extra="allow")

    @property
    def full_name(self) -> str:
        """The publisher name with its prefix, as Mir@bel displays it."""
        prefix = self.prefixe or ""
        name = self.nom or ""
        if prefix and not prefix.endswith(" "):
            prefix = f"{prefix} "
        return f"{prefix}{name}".strip()


class EditeurDetail(BaseModel):
    """The answer of ``/editeurs/{id}`` and ``/editeurs/idref/{idref}``.

    ``relations_titres`` lists the publisher's titles with their roles.
    """

    editeur: Editeur
    relations_titres: SafeList[EditeurTitre] = []

    model_config = ConfigDict(extra="allow")


__all__ = ["Editeur", "EditeurDetail", "EditeurTitre"]
