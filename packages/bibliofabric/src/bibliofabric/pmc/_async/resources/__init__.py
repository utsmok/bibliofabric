"""I/O resources; the single source of truth for the generated sync twins.

``scripts/unasync.py`` generates ``bibliofabric.pmc._sync`` from the modules
under ``_async/``. ``articles.py`` is the ID Converter and ``opendata.py`` is
the Open Data bucket; the pure modules (``config``, ``dialect``, ``ids``,
``s3``, ``models``, ``unwrapper``) stay one level up and are imported by both
variants.
"""
