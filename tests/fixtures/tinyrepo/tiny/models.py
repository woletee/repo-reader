"""Model building blocks."""


class Norm:
    """Scale an input."""

    def __init__(self, n):
        self.n = n

    def __call__(self, x):
        return x


class Linear:
    """Project an input."""

    def __init__(self, n):
        self.n = n

    def __call__(self, x):
        return x


class Downsample:
    def __init__(self, factor):
        self.factor = factor

    def __call__(self, x):
        return x


class Block(nn.Module):
    """One norm and a projection."""

    def __init__(self, n):
        super().__init__()
        self.norm = Norm(n)
        self.proj = Linear(n)

    def forward(self, x):
        x = self.norm(x)
        return self.proj(x)


class Encoder(Block):
    """Encoder: block path plus a downsample."""

    def __init__(self, n):
        super().__init__()
        self.norm = Norm(n)
        self.proj = Linear(n)
        self.down = Downsample(2)

    def forward(self, x):
        h = self.norm(x)
        h = self.proj(h)
        skip = x
        return self.down(h)


class Stack:
    """Layers assembled in __init__."""

    def __init__(self):
        self.first = Norm(1)
        self.second = Linear(1)
