"""Dependency-light rigid ICP alignment."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.spatial import cKDTree

from ..errors import AlignmentError
from .preprocessing import transform_points


@dataclass(frozen=True)
class AlignmentResult:
    """Output of rigid iterative closest-point registration."""

    transformation: np.ndarray
    aligned_points: np.ndarray
    fitness: float
    inlier_rmse: float
    iterations: int
    converged: bool


def align_icp(
    source_points: np.ndarray,
    target_points: np.ndarray,
    *,
    max_correspondence_distance: float,
    max_iterations: int,
    tolerance: float,
) -> AlignmentResult:
    """Align source to target with point-to-point ICP and an SVD rigid fit."""

    source = np.asarray(source_points, dtype=np.float64)
    target = np.asarray(target_points, dtype=np.float64)
    if len(source) < 3 or len(target) < 3:
        raise AlignmentError("ICP requires at least three source and target points")

    tree = cKDTree(target)
    transformation = np.eye(4)
    aligned = source.copy()
    previous_rmse = np.inf
    converged = False
    iteration_count = 0

    for iteration in range(1, max_iterations + 1):
        distances, indexes = tree.query(aligned, k=1, workers=1)
        inliers = distances <= max_correspondence_distance
        if np.count_nonzero(inliers) < 3:
            raise AlignmentError(
                "ICP found fewer than three correspondences. Increase "
                "max_correspondence_distance or provide a closer initial scan."
            )

        delta = _best_fit_transform(aligned[inliers], target[indexes[inliers]])
        aligned = transform_points(aligned, delta)
        transformation = delta @ transformation
        updated_distances, _ = tree.query(aligned, k=1, workers=1)
        accepted = updated_distances <= max_correspondence_distance
        rmse = float(np.sqrt(np.mean(np.square(updated_distances[accepted]))))
        iteration_count = iteration
        if abs(previous_rmse - rmse) <= tolerance:
            converged = True
            break
        previous_rmse = rmse

    final_distances, _ = tree.query(aligned, k=1, workers=1)
    accepted = final_distances <= max_correspondence_distance
    if not np.any(accepted):
        raise AlignmentError("ICP produced no accepted correspondences")
    return AlignmentResult(
        transformation=transformation,
        aligned_points=aligned,
        fitness=float(np.mean(accepted)),
        inlier_rmse=float(np.sqrt(np.mean(np.square(final_distances[accepted])))),
        iterations=iteration_count,
        converged=converged,
    )


def _best_fit_transform(source: np.ndarray, target: np.ndarray) -> np.ndarray:
    source_centroid = source.mean(axis=0)
    target_centroid = target.mean(axis=0)
    covariance = (source - source_centroid).T @ (target - target_centroid)
    u, _, vt = np.linalg.svd(covariance)
    rotation = vt.T @ u.T
    if np.linalg.det(rotation) < 0:
        vt[-1, :] *= -1
        rotation = vt.T @ u.T
    translation = target_centroid - rotation @ source_centroid
    result = np.eye(4)
    result[:3, :3] = rotation
    result[:3, 3] = translation
    return result
