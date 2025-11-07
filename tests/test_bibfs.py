import numpy as np
from graph_wave_search.core.grid import Grid
from graph_wave_search.core.neighbors import NeighborPolicy
from graph_wave_search.core.bibfs import bidirectional_bfs

def test_bibfs_simple():
    m = np.zeros((5,5), dtype=int)
    g = Grid.from_matrix(m)
    res = bidirectional_bfs(g, (0,0), (4,4), NeighborPolicy.FULL_8)
    assert res.found
    # with FULL_8 and unit weights, Chebyshev distance = 4
    assert res.distance == 4
