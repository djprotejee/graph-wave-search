import numpy as np
from graph_wave_search.core.grid import Grid
from graph_wave_search.core.neighbors import NeighborPolicy
from graph_wave_search.core.bfs import bfs

def test_bfs_simple():
    m = np.zeros((5,5), dtype=int)
    g = Grid.from_matrix(m)
    res = bfs(g, (0,0), (4,4), NeighborPolicy.ORTHO_4)
    assert res.found
    # Manhattan shortest path = 8 steps
    assert res.distance == 8
