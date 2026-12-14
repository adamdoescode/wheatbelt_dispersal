"""Monte Carlo trip simulator on the patch graph (numba)."""
import numpy as np
from numba import njit, prange

# outcome codes
PASS, FAIL_CROSS, FAIL_DEAD, FAIL_DIST, FAIL_START = 0, 1, 2, 3, 4


@njit(cache=True)
def _trip(indptr, indices, gaps, probs, cx, cy, origin, dest, dmax, tau, seed_state, visited, trail):
    cur = origin
    travelled = 0.0
    n_trail = 0
    visited[cur] = True
    trail[n_trail] = cur
    n_trail += 1
    outcome = FAIL_DEAD
    while True:
        if cur == dest:
            outcome = PASS
            break
        dcur = np.hypot(cx[cur] - cx[dest], cy[cur] - cy[dest])
        a, b = indptr[cur], indptr[cur + 1]
        tot = 0.0
        for k in range(a, b):
            j = indices[k]
            if visited[j] and j != dest:
                continue
            dj = np.hypot(cx[j] - cx[dest], cy[j] - cy[dest])
            tot += probs[k] * np.exp(-(dj - dcur) / tau)
        if tot <= 0.0:
            outcome = FAIL_DEAD
            break
        r = np.random.random() * tot
        acc = 0.0
        pick = -1
        for k in range(a, b):
            j = indices[k]
            if visited[j] and j != dest:
                continue
            dj = np.hypot(cx[j] - cx[dest], cy[j] - cy[dest])
            acc += probs[k] * np.exp(-(dj - dcur) / tau)
            pick = k
            if acc >= r:
                break
        j = indices[pick]
        travelled += np.hypot(cx[j] - cx[cur], cy[j] - cy[cur])
        if travelled > dmax:
            outcome = FAIL_DIST
            break
        if np.random.random() > probs[pick]:
            outcome = FAIL_CROSS
            break
        cur = j
        if n_trail < trail.shape[0]:
            trail[n_trail] = cur
            n_trail += 1
        visited[cur] = True
    for t in range(n_trail):
        visited[trail[t]] = False
    return outcome


@njit(parallel=True, cache=True)
def run_trips(indptr, indices, gaps, probs, cx, cy, origin, dest, n_trips, dmax, tau):
    n = indptr.shape[0] - 1
    out = np.zeros(n_trips, dtype=np.int8)
    n_chunks = 24
    per = (n_trips + n_chunks - 1) // n_chunks
    for c in prange(n_chunks):
        visited = np.zeros(n, dtype=np.bool_)
        trail = np.empty(20000, dtype=np.int64)
        for t in range(c * per, min(n_trips, (c + 1) * per)):
            out[t] = _trip(indptr, indices, gaps, probs, cx, cy, origin, dest, dmax, tau, 0, visited, trail)
    return out


def csr_arrays(A, edges_csr_gap):
    A = A.tocsr()
    return A.indptr.astype(np.int64), A.indices.astype(np.int64), edges_csr_gap.data, A.data
