"""Pydantic models for Mir@bel records.

The fields mirror the JSON answers of API version 1.6. Every model allows
extra fields, so Mir@bel keeps serving records when it adds a field.
"""

from .acces import Acces, AccesChanges, Collection
from .api import Redirection
from .editeur import Editeur, EditeurDetail
from .theme import Revue, Theme, ThemeParRevue
from .titre import EditeurTitre, Evaluation, Issn, Titre, TitreCommittee

__all__ = [
    "Acces",
    "AccesChanges",
    "Collection",
    "Editeur",
    "EditeurDetail",
    "EditeurTitre",
    "Evaluation",
    "Issn",
    "Redirection",
    "Revue",
    "Theme",
    "ThemeParRevue",
    "Titre",
    "TitreCommittee",
]
