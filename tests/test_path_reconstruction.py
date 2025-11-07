import numpy as np
from graph_wave_search.core.grid import Grid
from graph_wave_search.core.neighbors import NeighborPolicy
from graph_wave_search.core.bfs import bfs

def test_path_backtracking():
    g = Grid(3,3)
    res = bfs(g, (0,0), (2,2), NeighborPolicy.FULL_8)
    assert res.found
    assert res.path[0] == (0,0)
    assert res.path[-1] == (2,2)
