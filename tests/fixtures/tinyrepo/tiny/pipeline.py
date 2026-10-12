"""Run helpers in order."""

from tiny.models import Encoder
from tiny.helpers import normalize, finalize


def prepare(text):
    """Prepare text for the model."""
    return normalize(text)


def run(text):
    """Encode prepared text."""
    data = prepare(text)
    model = Encoder(8)
    return finalize(model.forward(data))
