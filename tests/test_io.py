from __future__ import annotations

import numpy as np
import pytest

from scanwitness import ComparisonConfig
from scanwitness.errors import PointCloudFormatError
from scanwitness.io import load_point_cloud, write_ascii_ply


def test_load_npy(tmp_path) -> None:
    points = np.arange(15, dtype=float).reshape((5, 3))
    path = tmp_path / "points.npy"
    np.save(path, points)
    cloud = load_point_cloud(path, ComparisonConfig())
    np.testing.assert_allclose(cloud.points, points)


def test_load_xyz_and_csv(tmp_path) -> None:
    points = np.array(((0, 1, 2), (3, 4, 5), (6, 7, 8)), dtype=float)
    xyz = tmp_path / "points.xyz"
    csv = tmp_path / "points.csv"
    np.savetxt(xyz, points)
    np.savetxt(csv, points, delimiter=",")
    np.testing.assert_allclose(load_point_cloud(xyz, ComparisonConfig()).points, points)
    np.testing.assert_allclose(load_point_cloud(csv, ComparisonConfig()).points, points)


def test_map_reader_skips_configured_header(tmp_path) -> None:
    points = np.array(((1, 2, 3), (4, 5, 6), (7, 8, 9)), dtype="<f4")
    path = tmp_path / "points.map"
    path.write_bytes(b"x" * 24 + points.tobytes())
    cloud = load_point_cloud(path, ComparisonConfig())
    np.testing.assert_allclose(cloud.points, points)


def test_map_reader_rejects_bad_payload(tmp_path) -> None:
    path = tmp_path / "bad.map"
    path.write_bytes(b"x" * 24 + b"bad")
    with pytest.raises(PointCloudFormatError, match="triplets"):
        load_point_cloud(path, ComparisonConfig())


def test_ascii_ply_round_trip_with_colors(tmp_path) -> None:
    points = np.array(((0, 0, 0), (1, 2, 3), (-1, 0.5, 2)), dtype=float)
    colors = np.array(((1, 0, 0), (0, 1, 0), (0.1, 0.2, 0.9)))
    path = write_ascii_ply(tmp_path / "points.ply", points, colors)
    cloud = load_point_cloud(path, ComparisonConfig())
    np.testing.assert_allclose(cloud.points, points)
    np.testing.assert_allclose(cloud.colors, np.rint(colors * 255) / 255, atol=1e-8)


def test_input_limit_is_deterministic(tmp_path) -> None:
    points = np.arange(300, dtype=float).reshape((-1, 3))
    path = tmp_path / "many.npy"
    np.save(path, points)
    config = ComparisonConfig(max_input_points=10)
    first = load_point_cloud(path, config).points
    second = load_point_cloud(path, config).points
    assert len(first) == 10
    np.testing.assert_array_equal(first, second)


def test_missing_file_has_clear_error(tmp_path) -> None:
    with pytest.raises(PointCloudFormatError, match="does not exist"):
        load_point_cloud(tmp_path / "missing.xyz", ComparisonConfig())
