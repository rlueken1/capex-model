"""Ward agglomerative clustering with medoid representatives (formulation 7.1.4). Deterministic: no seed, no BLAS."""
from __future__ import annotations

import numpy as np


def squared_distances(x: np.ndarray) -> np.ndarray:
    """Pairwise squared Euclidean distances by explicit element-wise differences (summation order independent of threads)."""
    return np.stack([((x[i] - x) ** 2).sum(axis=1) for i in range(len(x))]) if len(x) else np.zeros((0, 0))


def _merge_step(delta: np.ndarray, active: np.ndarray) -> tuple[int, int, float]:
    """Cheapest active pair (a < b); ties (exact float equality) go to the smallest (a, b) lexicographically."""
    masked = np.where(np.triu(np.outer(active, active), 1), delta, np.inf)
    a, b = np.unravel_index(int(np.argmin(masked)), masked.shape)
    return int(a), int(b), float(masked[a, b])


def _lance_williams(delta: np.ndarray, size: np.ndarray, a: int, b: int) -> np.ndarray:
    """Row of Ward costs from the merged cluster a u b to every cluster (Lance-Williams update)."""
    total = size[a] + size[b] + size
    return ((size[a] + size) * delta[a] + (size[b] + size) * delta[b] - size * delta[a, b]) / total


def ward_clusters(d2: np.ndarray, k: int) -> tuple[np.ndarray, list[tuple[int, int, float, int]]]:
    """Merge until k clusters remain. Returns labels (cluster id = smallest member row) and the merge history
    (id a, id b, cost, new size) in merge order."""
    n = len(d2)
    delta = 0.5 * d2
    size, active = np.ones(n), np.ones(n, dtype=bool)
    label, history = np.arange(n), []
    for _ in range(n - k):
        a, b, cost = _merge_step(delta, active)
        row = _lance_williams(delta, size, a, b)
        delta[a, :], delta[:, a] = row, row
        active[b] = False
        size[a] += size[b]
        label[label == b] = a
        history.append((a, b, cost, int(size[a])))
    return label, history


def medoid_rows(d2: np.ndarray, labels: np.ndarray) -> dict[int, int]:
    """Medoid of each cluster: the member with the least summed squared distance to the others (ties: earliest row)."""
    out = {}
    for c in np.unique(labels):
        members = np.flatnonzero(labels == c)
        out[int(c)] = int(members[np.argmin(d2[np.ix_(members, members)].sum(axis=1))])
    return out


def ward_cluster(x: np.ndarray, k: int) -> tuple[np.ndarray, dict[int, int], list[tuple[int, int, float, int]]]:
    """Labels, medoid row per label and merge history of Ward clustering of the rows of x into k clusters."""
    d2 = squared_distances(np.asarray(x, dtype=float))
    labels, history = ward_clusters(d2, k)
    return labels, medoid_rows(d2, labels), history


def ward_medoid(x: np.ndarray, k: int) -> tuple[np.ndarray, dict[int, int]]:
    """Formulation 7.1.4 API: (labels, medoids); labels = cluster id per row (smallest member row), medoids = {id: row}."""
    labels, medoids, _ = ward_cluster(x, k)
    return labels, medoids
