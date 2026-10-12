"""Language analyzers.

Register another language with ``register`` and it will be used for matching
file extensions. Unregistered files are still listed, with source and a light
outline.
"""

from repo_reader.analyze.generic import GenericAnalyzer
from repo_reader.analyze.python import PythonAnalyzer
from repo_reader.analyze.registry import for_path, register, registered, unregister

register(PythonAnalyzer())

__all__ = [
    "GenericAnalyzer",
    "PythonAnalyzer",
    "for_path",
    "register",
    "registered",
    "unregister",
]
