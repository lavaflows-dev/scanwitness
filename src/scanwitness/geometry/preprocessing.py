"""Deterministic point-cloud preprocessing."""

from __future__ import annotations

import numpy as np


def voxel_downsample(points: np.ndarray, voxel_size: float) -> np.ndarray:
    """Keep one centroid per occupied voxel."""

    xyz = np.asarray(points, dtype=np.float64)
    if voxel_size <= 0 or len(xyz) < 2:
        return xyz.copy()
    keys = np.floor(xyz / voxel_size).astype(np.int64)
    _, inverse, counts = np.unique(keys, axis=0, return_inverse=True, return_counts=True)
    sums = np.zeros((len(counts), 3), dtype=np.float64)
    np.add.at(sums, inverse, xyz)
    return sums / counts[:, None]


def transform_points(points: np.ndarray, transformation: np.ndarray) -> np.ndarray:
    """Apply a 4×4 homogeneous transformation to N×3 coordinates."""

    xyz = np.asarray(points, dtype=np.float64)
    matrix = np.asarray(transformation, dtype=np.float64)
    return xyz @ matrix[:3, :3].T + matrix[:3, 3]
