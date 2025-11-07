from __future__ import annotations
from typing import Iterable, List
from dataclasses import dataclass
import time
from ..core.grid import Grid
from ..core.neighbors import NeighborPolicy
from ..core.bfs import bfs
from ..core.bibfs import bidirectional_bfs
from ..services.io import export_result_csv

@dataclass
class ExperimentCase:
    rows: int
    cols: int
    density: float
    seed: int
    algo: str           # "BFS" or "BiBFS"
    policy: NeighborPolicy

def run_experiments(cases: Iterable[ExperimentCase], out_csv: str,
                    allow_corner_cut: bool=True) -> None:
    """Виконує серію експериментів і додає результати у CSV."""
    all_times: List[float] = []
    all_steps: List[int] = []

    cases = list(cases)
    total = len(cases)
    print(f"=== Running {total} experiments ===")

    for i, case in enumerate(cases, 1):
        g = Grid.random(case.rows, case.cols, case.density, case.seed)
        start, goal = (0,0), (case.rows-1, case.cols-1)
        if g.to_matrix()[start] == -1: g.set_obstacle(*start, blocked=False)
        if g.to_matrix()[goal] == -1: g.set_obstacle(*goal, blocked=False)

        t0 = time.perf_counter()
        if case.algo == "BFS":
            res = bfs(g, start, goal, case.policy, allow_corner_cut=allow_corner_cut)
        else:
            res = bidirectional_bfs(g, start, goal, case.policy, allow_corner_cut=allow_corner_cut)
        t1 = time.perf_counter()

        export_result_csv(out_csv, res, case.algo, case.policy.name,
                          case.rows, case.cols, case.seed)
        all_times.append(t1 - t0)
        all_steps.append(res.steps if hasattr(res, "steps") else -1)

        print(f"[{i}/{total}] {case.algo}-{case.policy.name} "
              f"seed={case.seed} done in {t1 - t0:.4f}s, steps={all_steps[-1]}")

    avg_time = sum(all_times) / len(all_times)
    print(f"\nAverage time: {avg_time:.4f}s over {total} runs.")
