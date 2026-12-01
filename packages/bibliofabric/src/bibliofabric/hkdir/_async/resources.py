"""Resource clients for the DBH publication-channel tables 850 to 853.

Table 850 carries the publishers (forlag), 851 the journals (tidsskrift),
852 the publisher level per year, and 853 the journal level per year. The
level tables have no single-record route: rows are keyed by channel id and
year together, so ``get()`` is unsupported there.
"""

from bibliofabric import unsupported_operation

from ..models import Journal, JournalLevel, Publisher, PublisherLevel
from .base import HkdirResource


class PublishersResource(HkdirResource[Publisher]):
    """Client for DBH table 850, the publication-channel publishers."""

    tabell_id = 850
    id_variabel = "Forlag id"
    model = Publisher


class JournalsResource(HkdirResource[Journal]):
    """Client for DBH table 851, the publication-channel journals."""

    tabell_id = 851
    id_variabel = "Tidsskrift id"
    model = Journal


class PublisherLevelsResource(HkdirResource[PublisherLevel]):
    """Client for DBH table 852, the publisher level per year."""

    tabell_id = 852
    id_variabel = "Forlag id"
    default_variabel = "Internasjonal tittel"
    model = PublisherLevel
    get = unsupported_operation(
        "get",
        use="search() with a DbhFilter on 'Forlag id' or 'År'; a level row "
        "is keyed by channel id and year together and has no single-record "
        "route",
    )
    exists = unsupported_operation(
        "exists",
        use="search() with a DbhFilter on 'Forlag id' or 'År'; a level row "
        "is keyed by channel id and year together and has no single-record "
        "route",
    )


class JournalLevelsResource(HkdirResource[JournalLevel]):
    """Client for DBH table 853, the journal level per year."""

    tabell_id = 853
    id_variabel = "Tidsskrift id"
    default_variabel = "Internasjonal tittel"
    model = JournalLevel
    get = unsupported_operation(
        "get",
        use="search() with a DbhFilter on 'Tidsskrift id' or 'År'; a level "
        "row is keyed by channel id and year together and has no "
        "single-record route",
    )
    exists = unsupported_operation(
        "exists",
        use="search() with a DbhFilter on 'Tidsskrift id' or 'År'; a level "
        "row is keyed by channel id and year together and has no "
        "single-record route",
    )


__all__ = [
    "JournalsResource",
    "JournalLevelsResource",
    "PublisherLevelsResource",
    "PublishersResource",
]
