"""Models for the SPARQL 1.1 JSON results of the query service.

The models live once in the core (:mod:`bibliofabric.sparql`); every SPARQL
client imports them from there.
"""

from bibliofabric.sparql import (
    SparqlBinding,
    SparqlBindingValue,
    SparqlHead,
    SparqlResult,
    SparqlResults,
)

__all__ = [
    "SparqlBinding",
    "SparqlBindingValue",
    "SparqlHead",
    "SparqlResult",
    "SparqlResults",
]
