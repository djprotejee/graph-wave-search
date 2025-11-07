from __future__ import annotations
from enum import Enum, auto
from typing import Iterable, Tuple, List

Coord = Tuple[int, int]

class NeighborPolicy(Enum):
    ORTHO_4 = auto()  # up, down, left, right
    DIAG_4 = auto()   # 4 diagonals only
    FULL_8 = auto()   # ORTHO_4 + DIAG_4

ORTHO_OFFSETS: List[Coord] = [(-1,0),(1,0),(0,-1),(0,1)]
DIAG_OFFSETS: List[Coord] = [(-1,-1),(-1,1),(1,-1),(1,1)]

def offsets_for(policy: NeighborPolicy) -> Iterable[Coord]:
    if policy is NeighborPolicy.ORTHO_4:
        return ORTHO_OFFSETS
    if policy is NeighborPolicy.DIAG_4:
        return DIAG_OFFSETS
    return ORTHO_OFFSETS + DIAG_OFFSETS
