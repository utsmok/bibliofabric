"""Async I/O modules; the single source of truth for the sync twins.

``scripts/unasync.py`` generates ``bibliofabric.mendeleydata._sync`` from these
modules at dev time. Only modules that do I/O live here; pure modules (config,
dialect constants, ids, models, unwrapper) stay one level up and are imported
by both variants. The resources live in the ``resources`` package, one module
per concept, with their shared base in ``resources/base.py``.
"""
