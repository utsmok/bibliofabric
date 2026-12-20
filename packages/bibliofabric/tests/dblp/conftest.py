"""Shared fixtures and payload builders used by both test variants.

Settings are built with every relevant field explicit (and ``_env_file=None``)
so the suite never depends on the developer's shell or ``.env``. The variant
``client`` fixtures live in ``tests/_async/conftest.py`` (and its generated
``tests/_sync`` twin).
"""

import pytest

from bibliofabric.dblp import DblpSettings

BASE_URL = "https://api.dblp.org/v1/"

#: A trimmed real record page (``/rec/journals/biodb/JoshiMKJIS25.xml``).
RECORD_XML = """<?xml version="1.0" encoding="US-ASCII"?>
<dblp>
<article key="journals/biodb/JoshiMKJIS25" mdate="2025-10-14">
<author orcid="0009-0006-0263-5829">Sarthak Joshi</author>
<author>Shailendu Mohapatra</author>
<title>GenDiS3 database: census on the prevalence of protein domain superfamilies.</title>
<year>2025</year>
<volume>2025</volume>
<journal>Database J. Biol. Databases Curation</journal>
<ee type="oa">https://doi.org/10.1093/database/baaf035</ee>
<url>db/journals/biodb/biodb2025.html#JoshiMKJIS25</url>
<stream>streams/journals/biodb</stream>
</article>
</dblp>
"""


@pytest.fixture
def settings():
    """Fast, deterministic settings: no throttle, no retries, and every
    optional field explicit so exported variables cannot leak in."""
    return DblpSettings(
        _env_file=None,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
        connect_timeout=None,
        follow_redirects=False,
        rate_limits={},
        user_agent=None,
        mailto=None,
    )


def envelope(hits: list, *, total: int | None = None, first: int = 0) -> dict:
    """Build a DBLP search envelope around complete hit objects."""
    return {
        "result": {
            "query": "test*",
            "status": {"@code": "200", "text": "OK"},
            "time": {"@unit": "msecs", "text": "0.5"},
            "completions": {
                "@total": "1",
                "@computed": "1",
                "@sent": "1",
                "c": {
                    "@sc": "1",
                    "@dc": "6",
                    "@oc": "19",
                    "@id": "81323",
                    "text": "test",
                },
            },
            "hits": {
                "@total": str(len(hits) if total is None else total),
                "@computed": str(len(hits)),
                "@sent": str(len(hits)),
                "@first": str(first),
                "hit": hits,
            },
        }
    }


def publ_hit(key: str = "journals/tods/Author01", **info_fields) -> dict:
    """One publication hit; ``info_fields`` override or add fields."""
    info = {
        "authors": {"author": [{"@pid": "12/5363", "text": "Adwait Joshi"}]},
        "title": "A publication about databases.",
        "venue": "SIGMOD",
        "year": "2024",
        "type": "Conference Paper",
        "access": "open",
        "key": key,
        "url": f"https://dblp.org/rec/{key}.html",
    }
    info.update(info_fields)
    return {"@score": "1", "@id": "1", "info": info, "url": "URL#1"}


def author_hit(
    name: str = "Gerhard Weikum",
    url: str = "https://dblp.org/pid/w/GerhardWeikum",
    **info_fields,
) -> dict:
    """One person hit; ``info_fields`` override or add fields."""
    info = {"author": name, "url": url}
    info.update(info_fields)
    return {"@score": "2", "@id": "3879098", "info": info, "url": "URL#3879098"}


def venue_hit(
    name: str = "ACM SIGMOD Conference (SIGMOD)",
    acronym: str = "SIGMOD",
    **info_fields,
) -> dict:
    """One venue hit; ``info_fields`` override or add fields."""
    info = {
        "venue": name,
        "acronym": acronym,
        "type": "Conference or Workshop",
        "url": "https://dblp.org/db/conf/sigmod/index.html",
    }
    info.update(info_fields)
    return {"@score": "1", "@id": "108", "info": info, "url": "URL#108"}
