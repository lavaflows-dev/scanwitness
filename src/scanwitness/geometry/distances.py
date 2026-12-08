"""Bidirectional nearest-neighbor evidence and aggregate metrics."""

from __future__ import annotations

import numpy as np
from scipy.spatial import cKDTree


def bidirectional_distances(
    reference_points: np.ndarray,
    aligned_test_points: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """Return test→reference and reference→test nearest-neighbor distances."""

    reference = np.asarray(reference_points, dtype=np.float64)
    test = np.asarray(aligned_test_points, dtype=np.float64)
    test_to_reference, _ = cKDTree(reference).query(test, k=1, workers=1)
    reference_to_test, _ = cKDTree(test).query(reference, k=1, workers=1)
    return test_to_reference, reference_to_test


def distance_metrics(
    test_to_reference: np.ndarray,
    reference_to_test: np.ndarray,
) -> dict[str, float]:
    """Compute the symmetric distance metrics used by built-in KPI plugins."""

    combined = np.concatenate(
        (
            np.asarray(test_to_reference, dtype=np.float64),
            np.asarray(reference_to_test, dtype=np.float64),
        )
    )
    return {
        "mean_symmetric": float(np.mean(combined)),
        "median_symmetric": float(np.median(combined)),
        "p95_symmetric": float(np.percentile(combined, 95)),
        "hausdorff": float(np.max(combined)),
    }
