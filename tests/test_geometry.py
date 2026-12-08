from __future__ import annotations

import numpy as np

from scanwitness.geometry import (
    align_icp,
    bidirectional_distances,
    distance_metrics,
    transform_points,
    voxel_downsample,
)


def test_transform_points() -> None:
    transform = np.eye(4)
    transform[:3, 3] = (1, -2, 3)
    result = transform_points(np.array(((0, 0, 0), (1, 1, 1))), transform)
    np.testing.assert_allclose(result, ((1, -2, 3), (2, -1, 4)))


def test_voxel_downsample_uses_centroid() -> None:
    points = np.array(((0.01, 0, 0), (0.02, 0, 0), (1, 1, 1)))
    result = voxel_downsample(points, 0.1)
    assert len(result) == 2
    assert any(np.allclose(row, (0.015, 0, 0)) for row in result)


def test_icp_aligns_close_rigid_cloud(close_cloud_pair) -> None:
    reference, test = close_cloud_pair
    result = align_icp(
        test,
        reference,
        max_correspondence_distance=0.2,
        max_iterations=80,
        tolerance=1e-9,
    )
    assert result.fitness > 0.99
    assert result.inlier_rmse < 1e-5
    np.testing.assert_allclose(result.aligned_points, reference, atol=1e-4)


def test_bidirectional_metrics_identical_clouds(asymmetric_cloud) -> None:
    forward, backward = bidirectional_distances(asymmetric_cloud, asymmetric_cloud)
    metrics = distance_metrics(forward, backward)
    assert metrics["mean_symmetric"] == 0.0
    assert metrics["hausdorff"] == 0.0


def test_distance_metrics_use_both_directions() -> None:
    metrics = distance_metrics(np.array((0.0, 1.0)), np.array((2.0, 3.0)))
    assert metrics["mean_symmetric"] == 1.5
    assert metrics["median_symmetric"] == 1.5
    assert metrics["hausdorff"] == 3.0
