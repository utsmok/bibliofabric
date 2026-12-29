"""Async I/O modules; the single source of truth for the sync twins.

``scripts/unasync.py`` generates ``bibliofabric.pangaea._sync`` from these
modules at dev time. Only modules that do I/O live here; the pure modules
(``config``, ``dialect``, ``ids``, ``models``, ``thumb``, ``unwrapper``)
stay one level up and are imported by both variants.
"""
