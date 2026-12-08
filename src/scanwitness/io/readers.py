"""Point-cloud readers with a small, dependable core and optional Open3D support."""

from __future__ import annotations

import logging
from pathlib import Path

import numpy as np

from ..config import ComparisonConfig
from ..errors import PointCloudFormatError
from ..models import PointCloud


def load_point_cloud(
    path: str | Path,
    config: ComparisonConfig,
    logger: logging.Logger | None = None,
) -> PointCloud:
    """Load a supported point cloud and apply the configured deterministic limit."""

    source = Path(path).expanduser().resolve()
    if not source.is_file():
        raise PointCloudFormatError(f"Point-cloud file does not exist: {source}")

    suffix = source.suffix.lower()
    try:
        if suffix == ".map":
            cloud = _read_map(source, config.map_header_size_bytes)
        elif suffix == ".npy":
            cloud = _read_npy(source)
        elif suffix in {".xyz", ".txt", ".csv"}:
            cloud = _read_text(source)
        elif suffix == ".ply":
            cloud = _read_ascii_ply(source)
        else:
            cloud = _read_with_open3d(source)
    except PointCloudFormatError:
        raise
    except (OSError, ValueError, UnicodeError) as exc:
        raise PointCloudFormatError(f"Could not read point cloud {source}: {exc}") from exc

    if len(cloud.points) > config.max_input_points:
        original_count = len(cloud.points)
        indexes = np.linspace(
            0,
            len(cloud.points) - 1,
            config.max_input_points,
            dtype=np.int64,
        )
        cloud = PointCloud(
            points=cloud.points[indexes],
            colors=cloud.colors[indexes] if cloud.colors is not None else None,
            source_format=cloud.source_format,
        )
        if logger:
            logger.warning(
                "Limited %s from %d to %d points",
                source.name,
                original_count,
                config.max_input_points,
            )

    if len(cloud.points) < 3:
        raise PointCloudFormatError(f"Point cloud must contain at least three points: {source}")
    return cloud


def _read_map(path: Path, header_size: int) -> PointCloud:
    raw = path.read_bytes()
    payload = raw[header_size:]
    if len(payload) == 0 or len(payload) % 12:
        raise PointCloudFormatError(
            f"Invalid .map payload after {header_size}-byte header; "
            "expected float32 XYZ triplets"
        )
    points = np.frombuffer(payload, dtype="<f4").reshape((-1, 3)).astype(np.float64)
    return PointCloud(points=points, source_format="map")


def _read_npy(path: Path) -> PointCloud:
    data = np.load(path, allow_pickle=False)
    return PointCloud(points=data, source_format="npy")


def _read_text(path: Path) -> PointCloud:
    delimiter = "," if path.suffix.lower() == ".csv" else None
    try:
        data = np.loadtxt(path, delimiter=delimiter, comments="#", ndmin=2)
    except ValueError:
        # A CSV header is common; retry after one row.
        if delimiter is None:
            raise
        data = np.loadtxt(path, delimiter=delimiter, comments="#", skiprows=1, ndmin=2)
    if data.shape[1] < 3:
        raise PointCloudFormatError("Text point cloud must contain at least X, Y, Z columns")
    colors = None
    if data.shape[1] >= 6:
        colors = data[:, 3:6].astype(np.float64)
        if np.nanmax(colors) > 1.0:
            colors = colors / 255.0
    return PointCloud(points=data[:, :3], colors=colors, source_format=path.suffix[1:])


def _read_ascii_ply(path: Path) -> PointCloud:
    with path.open("rb") as stream:
        first = stream.readline().decode("ascii", errors="strict").strip()
        if first != "ply":
            raise PointCloudFormatError("PLY file is missing the 'ply' signature")

        vertex_count: int | None = None
        vertex_properties: list[str] = []
        in_vertex = False
        is_ascii = False
        while True:
            raw_line = stream.readline()
            if not raw_line:
                raise PointCloudFormatError("PLY header is missing end_header")
            line = raw_line.decode("ascii", errors="strict").strip()
            parts = line.split()
            if parts[:2] == ["format", "ascii"]:
                is_ascii = True
            elif parts[:2] == ["element", "vertex"] and len(parts) == 3:
                vertex_count = int(parts[2])
                in_vertex = True
            elif parts[:1] == ["element"] and parts[1:2] != ["vertex"]:
                in_vertex = False
            elif in_vertex and parts[:1] == ["property"] and len(parts) >= 3:
                if parts[1] == "list":
                    raise PointCloudFormatError(
                        "List properties are not supported for PLY vertices"
                    )
                vertex_properties.append(parts[-1])
            elif line == "end_header":
                break

        if not is_ascii:
            return _read_with_open3d(path)
        if vertex_count is None or vertex_count < 1:
            raise PointCloudFormatError("PLY header has no vertices")

        required = ("x", "y", "z")
        if any(name not in vertex_properties for name in required):
            raise PointCloudFormatError("PLY vertices must define x, y, and z properties")
        rows: list[list[float]] = []
        for _ in range(vertex_count):
            line = stream.readline()
            if not line:
                raise PointCloudFormatError("PLY ended before all vertices were read")
            values = line.decode("ascii", errors="strict").split()
            if len(values) < len(vertex_properties):
                raise PointCloudFormatError("PLY vertex row has fewer values than its header")
            rows.append([float(value) for value in values[: len(vertex_properties)]])

    data = np.asarray(rows, dtype=np.float64)
    indexes = {name: index for index, name in enumerate(vertex_properties)}
    points = data[:, [indexes["x"], indexes["y"], indexes["z"]]]
    color_names = (
        ("red", "green", "blue")
        if {"red", "green", "blue"} <= indexes.keys()
        else ("r", "g", "b")
    )
    colors = None
    if set(color_names) <= indexes.keys():
        colors = data[:, [indexes[name] for name in color_names]]
        if np.nanmax(colors) > 1.0:
            colors = colors / 255.0
    return PointCloud(points=points, colors=colors, source_format="ply")


def _read_with_open3d(path: Path) -> PointCloud:
    try:
        import open3d as o3d
    except ImportError as exc:
        raise PointCloudFormatError(
            f"{path.suffix or 'This'} format requires the optional Open3D dependency. "
            "Install it with: pip install 'scanwitness[open3d]'"
        ) from exc
    cloud = o3d.io.read_point_cloud(str(path))
    points = np.asarray(cloud.points)
    if not len(points):
        raise PointCloudFormatError(f"Open3D found no points in {path}")
    colors = np.asarray(cloud.colors) if cloud.has_colors() else None
    return PointCloud(points=points, colors=colors, source_format=path.suffix[1:])
