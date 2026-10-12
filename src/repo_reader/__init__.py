"""Turn a repository into one offline HTML codebase reader."""

__version__ = "0.1.0"


def build_reader(*args, **kwargs):
    from repo_reader.build import build_reader as _build

    return _build(*args, **kwargs)


__all__ = ["__version__", "build_reader"]
