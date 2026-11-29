"""Async I/O modules; the single source of truth for the sync twins.

``scripts/unasync.py`` generates ``bibliofabric.rxiv._sync`` from these modules at
dev time. Pure modules (config, dialect, models, unwrapper) stay one level up
and are imported by both variants.
"""
