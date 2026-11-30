"""The title record of Mir@bel and its nested parts.

A "titre" is one title in the publication history of a journal ("revue").
Search results, ``/titres/{id}`` records, and the titles embedded in a
``/revues/{id}`` answer share this shape.
"""

from pydantic import BaseModel, ConfigDict

from bibliofabric import SafeList, SafeStr


class EditeurTitre(BaseModel):
    """One publisher relation of a title.

    ``precedent`` marks a former publisher that no longer publishes the
    title. ``editeur_id`` and ``titre_id`` reference the ``/editeurs/{id}``
    and ``/titres/{id}`` records.
    """

    editeur: SafeStr | None = None
    editeur_id: int | None = None
    precedent: bool | None = None
    role: SafeStr | None = None
    titre: SafeStr | None = None
    titre_id: int | None = None

    model_config = ConfigDict(extra="allow")


class Issn(BaseModel):
    """One ISSN record attached to a title.

    ``support`` is one of ``inconnu``, ``papier``, ``electronique`` and
    ``statut`` one of ``en cours``, ``sans``, ``valide``. The ``issn`` field
    carries the ISSN-P or ISSN-E matching the support; ``issnl`` is the
    linking ISSN when known.
    """

    bnfark: SafeStr | None = None
    issn: SafeStr | None = None
    issnl: SafeStr | None = None
    paysalpha2issn: SafeStr | None = None
    statut: SafeStr | None = None
    sudocnoholding: bool | None = None
    sudocppn: SafeStr | None = None
    support: SafeStr | None = None
    worldcatocn: int | None = None

    model_config = ConfigDict(extra="allow")


class TitreCommittee(BaseModel):
    """Link to the page describing the editorial bodies of a title."""

    url: SafeStr | None = None

    model_config = ConfigDict(extra="allow")


class Evaluation(BaseModel):
    """Peer-review statement of a title.

    ``statut`` is documented as a string, but live records also carry the
    boolean ``true``; both spellings validate.
    """

    evaluation: SafeList[str] = []
    statut: bool | SafeStr | None = None
    url: SafeStr | None = None

    model_config = ConfigDict(extra="allow")


class Titre(BaseModel):
    """A Mir@bel title record.

    ``prefixe`` holds the leading article that Mir@bel strips from ``titre``
    ("Le Monde" is ``prefixe="Le "``, ``titre="Monde"``). ``editeurs`` lists
    the names of the current publishers; ``relations_editeurs`` carries the
    typed publisher relations and is only present on detail answers.
    """

    id: int | None = None
    revueid: int | None = None
    obsoletepar: int | None = None
    titre: SafeStr | None = None
    prefixe: SafeStr | None = None
    sigle: SafeStr | None = None
    datedebut: SafeStr | None = None
    datefin: SafeStr | None = None
    url: SafeStr | None = None
    periodicite: SafeStr | None = None
    identifiantpartenaire: SafeStr | None = None
    identifiantpartenaireurl: SafeStr | None = None
    bouquetpartenaire: SafeStr | None = None
    editeurs: SafeList[str] = []
    langues: SafeList[str] = []
    labellisation: SafeList[str] = []
    liens: SafeList[str] = []
    liensext: SafeList[SafeList[str]] = []
    url_revue_mirabel: SafeStr | None = None
    issns: SafeList[Issn] = []
    comite_editorial: TitreCommittee | None = None
    evaluation_par_pairs: Evaluation | None = None
    relations_editeurs: SafeList[EditeurTitre] = []

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    @property
    def full_title(self) -> str:
        """The title with its prefix, as Mir@bel displays it."""
        prefix = self.prefixe or ""
        title = self.titre or ""
        if prefix and not prefix.endswith(" "):
            prefix = f"{prefix} "
        return f"{prefix}{title}".strip()

    @property
    def issn_values(self) -> list[str]:
        """The ISSN-P and ISSN-E values carried by this title."""
        return [record.issn for record in self.issns if record.issn]


__all__ = ["Evaluation", "Issn", "Titre", "TitreCommittee"]
