from __future__ import annotations
from typing import Tuple, Optional
import numpy as np

from .neighbors import NeighborPolicy, offsets_for

Coord = Tuple[int, int]

class Grid:
    """
    Матриця -1 (стіна) / 0 (вільно).
    """
    def __init__(self, rows: int, cols: int, matrix: Optional[np.ndarray]=None) -> None:
        if matrix is None:
            self._m = np.zeros((rows, cols), dtype=np.int8)
        else:
            assert matrix.ndim == 2
            self._m = matrix.astype(np.int8, copy=True)
        self.rows, self.cols = self._m.shape

    @staticmethod
    def from_matrix(matrix: np.ndarray) -> "Grid":
        return Grid(matrix.shape[0], matrix.shape[1], matrix)

    @staticmethod
    def random(rows: int, cols: int, density: float, seed: Optional[int]=None) -> "Grid":
        """
        density: частка перешкод від 0 до 1.
        """
        rng = np.random.default_rng(seed)
        m = (rng.random((rows, cols)) < density).astype(np.int8) * -1
        return Grid.from_matrix(m)

    def in_bounds(self, r: int, c: int) -> bool:
        return 0 <= r < self.rows and 0 <= c < self.cols

    def is_free(self, r: int, c: int) -> bool:
        return self._m[r, c] == 0

    def set_obstacle(self, r: int, c: int, blocked: bool=True) -> None:
        self._m[r, c] = -1 if blocked else 0

    def toggle_obstacle(self, r: int, c: int) -> None:
        self.set_obstacle(r, c, blocked=self.is_free(r, c))

    def neighbors(self, r: int, c: int, policy: NeighborPolicy, allow_corner_cut: bool=True):
        for dr, dc in offsets_for(policy):
            nr, nc = r + dr, c + dc
            if not self.in_bounds(nr, nc):
                continue
            if self._m[nr, nc] == -1:
                continue
            if (dr != 0 and dc != 0) and not allow_corner_cut:
                # для діагонального кроку заборонити "врізання в кут"
                if self._m[r, c+dc] == -1 and self._m[r+dr, c] == -1:
                    continue
            yield (nr, nc)

    def to_matrix(self) -> np.ndarray:
        return self._m.copy()

    # I/O
    def save_csv(self, path: str) -> None:
        np.savetxt(path, self._m, fmt="%d", delimiter=",")

    @staticmethod
    def load_csv(path: str) -> "Grid":
        m = np.loadtxt(path, dtype=np.int8, delimiter=",")
        return Grid.from_matrix(m)

    def save_npy(self, path: str) -> None:
        np.save(path, self._m)

    @staticmethod
    def load_npy(path: str) -> "Grid":
        m = np.load(path)
        return Grid.from_matrix(m)
