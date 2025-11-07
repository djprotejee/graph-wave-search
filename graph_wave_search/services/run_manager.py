from __future__ import annotations
from typing import Callable, Optional
from ..core.grid import Grid
from ..core.neighbors import NeighborPolicy
from ..core.bfs import bfs
from ..core.bibfs import bidirectional_bfs
from ..core.types import SearchResult, Coord

class RunManager:
    def __init__(self, grid: Grid):
        self.grid = grid
        self.last_result: Optional[SearchResult] = None

    def run(self, start: Coord, goal: Coord, algo: str,
            policy: NeighborPolicy, allow_corner_cut: bool=True,
            on_finish: Optional[Callable[[SearchResult], None]] = None) -> SearchResult:
        if algo == "BFS":
            res = bfs(self.grid, start, goal, policy, collect_frontiers=True,
                      allow_corner_cut=allow_corner_cut)
        elif algo == "BiBFS":
            res = bidirectional_bfs(self.grid, start, goal, policy, collect_frontiers=True,
                                    allow_corner_cut=allow_corner_cut)
        else:
            raise ValueError("Unknown algorithm")
        self.last_result = res
        if on_finish:
            on_finish(res)
        return res
