"""Async I/O modules; the single source of truth for the sync twins.

``scripts/unasync.py`` generates ``bibliofabric.wanfang._sync`` from these modules at
dev time. Only modules that do I/O live here; pure modules (config, dialect
constants, filters, models, unwrapper) stay one level up and are imported by
these modules. Never hand-edit the generated ``_sync`` twins.
"""
