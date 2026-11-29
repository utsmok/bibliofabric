"""Async I/O modules; the single source of truth for the sync twins.

``scripts/unasync.py`` generates ``bibliofabric.doi._sync`` from these modules at dev
time. Only modules that do I/O live here; pure modules (config, dialect,
media types, models, unwrapper) stay one level up and are imported by both
variants.
"""
