"""Patch graph: edge-to-edge gaps, dispersal kernels, max-probability paths."""
import numpy as np, geopandas as gpd, shapely
from scipy.sparse import coo_matrix, csr_matrix
from scipy.sparse.csgraph import dijkstra
from .patches import INTERIM

# Illustrative guild parameters (ASSUMED, not from literature): mean gap-crossing
# distance (m) of a negative-exponential kernel and a hard max single gap (m).
GUILDS = {
    "sedentary": dict(mean_gap=150.0, max_gap=1_000.0),
    "intermediate": dict(mean_gap=500.0, max_gap=3_000.0),
    "mobile": dict(mean_gap=2_000.0, max_gap=8_000.0),
}


def gap_edges(patches, max_gap, min_area_ha=1.0, force=False):
    """All patch pairs with edge-to-edge distance <= max_gap. Returns DataFrame i,j,d (node idx)."""
    out = INTERIM / f"edges_{int(max_gap)}_{min_area_ha}.parquet"
    import pandas as pd
    if out.exists() and not force:
        return pd.read_parquet(out)
    geoms = patches.geometry.values
    tree = shapely.STRtree(geoms)
    i, j = tree.query(geoms, predicate="dwithin", distance=max_gap)
    keep = i < j
    i, j = i[keep], j[keep]
    d = shapely.distance(geoms[i], geoms[j])
    e = pd.DataFrame({"i": i, "j": j, "d": d})
    e.to_parquet(out)
    return e


def kernel(d, mean_gap, max_gap):
    p = np.exp(-np.asarray(d) / mean_gap)
    return np.where(np.asarray(d) <= max_gap, p, 0.0)


def prob_matrix(n, edges, guild):
    g = GUILDS[guild]
    e = edges[edges.d <= g["max_gap"]]
    p = kernel(e.d.values, g["mean_gap"], g["max_gap"])
    # touching/adjacent patches (d=0) get p=1
    A = coo_matrix((np.r_[p, p], (np.r_[e.i, e.j], np.r_[e.j, e.i])), shape=(n, n)).tocsr()
    return A


def best_path_prob(A, sources):
    """Max-product path probability from each source to every node (Dijkstra on -ln p)."""
    W = A.copy()
    W.data = -np.log(np.clip(W.data, 1e-300, 1.0))
    # zero weights vanish in sparse; nudge to epsilon
    W.data = np.maximum(W.data, 1e-9)
    D, pred = dijkstra(W, directed=False, indices=sources, return_predecessors=True)
    return np.exp(-D), pred
