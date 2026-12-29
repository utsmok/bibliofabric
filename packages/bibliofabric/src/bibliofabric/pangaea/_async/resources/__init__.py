"""I/O resources; the single source of truth for the generated sync twins.

``scripts/unasync.py`` generates ``bibliofabric.pangaea._sync`` from the
modules under ``_async/``. ``datasets.py`` reads the DOI landing and
``metadata.py`` the search index; the pure modules (``config``, ``dialect``,
``ids``, ``models``, ``thumb``, ``unwrapper``) stay one level up and are
imported by both variants.
"""
