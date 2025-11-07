from __future__ import annotations
from collections import deque
from typing import List, Tuple
import numpy as np

from .grid import Grid
from .neighbors import NeighborPolicy
from .metrics import perf_timer
from .path_utils import reconstruct_path
from .types import SearchResult, Coord

def bfs(grid: Grid, start: Coord, goal: Coord,
        policy: NeighborPolicy, collect_frontiers: bool = True,
        allow_corner_cut: bool = True) -> SearchResult:
    rows, cols = grid.rows, grid.cols
    visited = np.zeros((rows, cols), dtype=bool)
    parent = np.full((rows, cols, 2), -1, dtype=np.int32)
    level_map = np.full((rows, cols), -1, dtype=np.int32)   # <-- масив рівнів

    q: deque[Coord] = deque()
    expansions = 0
    frontier_steps: list[list[Coord]] = []

    q.append(start)
    visited[start] = True
    parent[start] = (-1, -1)
    level_map[start] = 0

    with perf_timer() as elapsed:
        found = False
        if collect_frontiers:
            frontier_steps.append([start])
        while q:
            level_count = len(q) if collect_frontiers else None
            cur_front: list[Coord] = []
            for _ in range(len(q) if level_count is None else level_count):
                v = q.popleft()
                expansions += 1
                if v == goal:
                    found = True
                    break
                for w in grid.neighbors(v[0], v[1], policy, allow_corner_cut=allow_corner_cut):
                    if not visited[w]:
                        visited[w] = True
                        parent[w] = (v[0], v[1])
                        level_map[w] = level_map[v] + 1
                        q.append(w)
                        if collect_frontiers:
                            cur_front.append(w)
            if found:
                break
            if collect_frontiers and cur_front:
                frontier_steps.append(cur_front)

    path: List[Coord] = []
    if found:
        path = reconstruct_path(parent, start, goal)
    distance_val = len(path) - 1 if path else -1

    return SearchResult(
        found=found,
        path=path,
        distance=distance_val,
        expansions=expansions,
        elapsed_ms=elapsed(),
        visited_mask=visited,
        frontier_by_step=frontier_steps,
        level_map=level_map,          # сюди летить масив, а не скаляр
    )
