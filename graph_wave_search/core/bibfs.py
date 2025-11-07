from __future__ import annotations
from collections import deque
from typing import Optional, List
import numpy as np

from .grid import Grid
from .neighbors import NeighborPolicy
from .metrics import perf_timer
from .path_utils import join_paths
from .types import SearchResult, Coord

def bidirectional_bfs(grid: Grid, start: Coord, goal: Coord,
                      policy: NeighborPolicy, collect_frontiers: bool = True,
                      allow_corner_cut: bool = True) -> SearchResult:
    if start == goal:
        return SearchResult(True, [start], 0, 0, 0.0,
                            visited_mask=np.zeros((grid.rows, grid.cols), dtype=bool),
                            frontier_by_step=[[start]],
                            level_map=np.full((grid.rows, grid.cols), -1, dtype=np.int32),
                            visited_mask_s=None, visited_mask_t=None,
                            level_map_s=None, level_map_t=None,
                            frontier_bi_steps=[([start], [goal])])

    rows, cols = grid.rows, grid.cols
    vs = np.zeros((rows, cols), dtype=bool)
    vt = np.zeros((rows, cols), dtype=bool)
    ps = np.full((rows, cols, 2), -1, dtype=np.int32)
    pt = np.full((rows, cols, 2), -1, dtype=np.int32)

    dist_s = np.full((rows, cols), -1, dtype=np.int32)  # рівні від старту
    dist_t = np.full((rows, cols), -1, dtype=np.int32)  # рівні від фінішу

    qs: deque[Coord] = deque([start])
    qt: deque[Coord] = deque([goal])
    vs[start] = True;
    vt[goal] = True
    ps[start] = (-1, -1);
    pt[goal] = (-1, -1)
    dist_s[start] = 0;
    dist_t[goal] = 0

    expansions = 0
    meet: Optional[Coord] = None
    bi_steps: list[tuple[list[Coord], list[Coord]]] = []  # (S, T)

    with perf_timer() as elapsed:
        while qs and qt and meet is None:
            # розширюємо коротшу чергу; записуємо фронти окремо
            if len(qs) <= len(qt):
                level = len(qs)
                cur_s: list[Coord] = []
                for _ in range(level):
                    v = qs.popleft()
                    expansions += 1
                    for w in grid.neighbors(v[0], v[1], policy, allow_corner_cut=allow_corner_cut):
                        if not vs[w]:
                            vs[w] = True
                            ps[w] = (v[0], v[1])
                            dist_s[w] = dist_s[v] + 1
                            qs.append(w)
                            cur_s.append(w)
                            if vt[w]:
                                meet = w;
                                break
                    if meet is not None: break
                bi_steps.append((cur_s, []))
            else:
                level = len(qt)
                cur_t: list[Coord] = []
                for _ in range(level):
                    v = qt.popleft()
                    expansions += 1
                    for w in grid.neighbors(v[0], v[1], policy, allow_corner_cut=allow_corner_cut):
                        if not vt[w]:
                            vt[w] = True
                            pt[w] = (v[0], v[1])
                            dist_t[w] = dist_t[v] + 1
                            qt.append(w)
                            cur_t.append(w)
                            if vs[w]:
                                meet = w;
                                break
                    if meet is not None: break
                bi_steps.append(([], cur_t))

    found = meet is not None
    path: List[Coord] = []
    if found and meet is not None:
        path = join_paths(meet, ps, pt, start, goal)
    dist_val = len(path) - 1 if path else -1
    visited_union = np.logical_or(vs, vt)

    return SearchResult(
        found=found,
        path=path,
        distance=dist_val,
        expansions=expansions,
        elapsed_ms=elapsed(),
        visited_mask=visited_union,
        frontier_by_step=[],  # не використовуємо для BiBFS
        level_map=None,
        visited_mask_s=vs, visited_mask_t=vt,
        level_map_s=dist_s, level_map_t=dist_t,
        frontier_bi_steps=bi_steps
    )
