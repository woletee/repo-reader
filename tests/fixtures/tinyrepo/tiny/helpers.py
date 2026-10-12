"""Small string helpers."""


def normalize(text):
    """Trim a string."""
    return _clean(text)


def _clean(text):
    return text.strip().lower()


def finalize(value):
    """Wrap a result."""
    return _wrap(_clean(str(value)))


def _wrap(value):
    return {"value": value}
