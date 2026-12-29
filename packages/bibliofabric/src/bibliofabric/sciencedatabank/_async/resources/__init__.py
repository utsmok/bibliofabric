"""I/O resources; the single source of truth for the generated sync twins.

``scripts/unasync.py`` generates ``bibliofabric.sciencedatabank._sync`` from
the modules under ``_async/``. ``datasets.py`` is the one resource; the pure
modules (``config``, ``dialect``, ``ids``, ``models``) stay one level up and
are imported by both variants.
"""
