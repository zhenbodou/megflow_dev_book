"""TEACHING SIMULATION: NCHW -> NMC logical view.

Python lists are not Rust ndarray views; this module models the row order and
allocation semantics so learners can verify the mapping before reading the Rust
implementation. It is not a performance benchmark of the real runtime.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List, Sequence


@dataclass(frozen=True)
class NMCView:
    data: Sequence[float]
    n: int
    m: int
    c: int

    def row(self, batch: int, m_index: int) -> List[float]:
        if not 0 <= batch < self.n or not 0 <= m_index < self.m:
            raise IndexError("batch/candidate index out of range")
        base = batch * self.c * self.m + m_index
        return [self.data[base + channel * self.m] for channel in range(self.c)]

    def rows(self) -> Iterable[List[float]]:
        for batch in range(self.n):
            for m_index in range(self.m):
                yield self.row(batch, m_index)


def nchw_to_nmc_view(data: Sequence[float], shape: Sequence[int]) -> NMCView:
    if any(type(v) is not int or v <= 0 for v in shape):
        raise ValueError("shape dimensions must be positive integers")
    if len(shape) == 4:
        n, c, h, w = shape
        m = h * w
    elif len(shape) == 3:
        n, c, m = shape
    else:
        raise ValueError("expected NCHW (4-D) or NCM (3-D)")
    expected = n * c * m
    if len(data) != expected:
        raise ValueError(f"data length {len(data)} != {expected}")
    return NMCView(data=data, n=n, m=m, c=c)


def materialize_nhwc(data: Sequence[float], shape: Sequence[int]) -> List[float]:
    """The slow teaching path: allocate and copy all elements."""
    view = nchw_to_nmc_view(data, shape)
    out: List[float] = []
    for row in view.rows():
        out.extend(row)
    return out


def materialize_copy_count(shape: Sequence[int]) -> int:
    if len(shape) == 4:
        n, c, h, w = shape
        return n * c * h * w
    if len(shape) == 3:
        n, c, m = shape
        return n * c * m
    raise ValueError("expected NCHW (4-D) or NCM (3-D)")
