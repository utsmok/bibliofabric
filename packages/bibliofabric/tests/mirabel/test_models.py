"""Pure model and filter tests; no I/O, run once for both variants."""

import pytest
from pydantic import ValidationError as PydanticValidationError

from bibliofabric.mirabel import (
    Acces,
    Editeur,
    Redirection,
    Revue,
    Titre,
    TitreFilters,
)

from .conftest import load_fixture

TITRE = load_fixture("titre_detail.json")
REVUE = load_fixture("revue_detail.json")
EDITEUR = load_fixture("editeur_detail.json")


def test_full_title_with_prefix():
    prefixed = Titre.model_validate({**TITRE, "titre": "Monde", "prefixe": "Le "})
    assert prefixed.full_title == "Le Monde"
    assert Titre.model_validate(TITRE).full_title == "Maghreb-Machrek"


def test_issn_values():
    titre = Titre.model_validate(TITRE)
    assert titre.issn_values == ["1660-7880"]


def test_latest_titre():
    revue = Revue.model_validate(REVUE)
    assert revue.latest_titre is not None
    assert revue.latest_titre.id == revue.titres[0].id
    assert Revue.model_validate({"id": 1}).latest_titre is None


def test_editeur_full_name():
    editeur = Editeur.model_validate(
        {**EDITEUR["editeur"], "nom": "Observatoire", "prefixe": "L'"}
    )
    assert editeur.full_name == "L' Observatoire"


def test_acces_defaults_for_missing_fields():
    acces = Acces.model_validate({"id": 5})
    assert acces.issn == []
    assert acces.collections == []
    assert acces.nodebut is None


def test_redirection_reads_the_wire_name():
    redirection = Redirection.model_validate({"code": 301, "nouvelid": 14})
    assert redirection.nouvel_id == 14
    assert Redirection.model_validate({"nouvel_id": 7}).nouvel_id == 7


def test_extra_fields_are_kept():
    titre = Titre.model_validate({**TITRE, "brand_new_field": [1, 2]})
    assert (titre.model_extra or {}).get("brand_new_field") == [1, 2]


def test_titre_filters_reject_unknown_fields():
    with pytest.raises(PydanticValidationError):
        TitreFilters.model_validate({"not_a_param": 1})
