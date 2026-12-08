"""Inline SVG evidence views for the self-contained HTML report."""

from __future__ import annotations

import html

import numpy as np


def overlay_svg(
    reference_points: np.ndarray,
    aligned_test_points: np.ndarray,
    *,
    max_points_per_cloud: int,
) -> str:
    """Render an XY overlay without JavaScript, WebGL, or canvas."""

    reference = _sample(reference_points, max_points_per_cloud)
    test = _sample(aligned_test_points, max_points_per_cloud)
    bounds = _bounds(np.vstack((reference[:, :2], test[:, :2])))
    reference_circles = _circles(reference[:, :2], bounds, "#94a3b8", 0.64, 2.2)
    test_circles = _circles(test[:, :2], bounds, "#ff5a2b", 0.82, 1.1)
    return _svg_shell(
        reference_circles + test_circles,
        "Top-down registration overlay: reference points are gray and aligned "
        "test points are orange.",
    )


def deviation_svg(
    aligned_test_points: np.ndarray,
    distances: np.ndarray,
    *,
    max_points: int,
    threshold: float,
) -> str:
    """Render aligned test points colored by nearest-neighbor deviation."""

    indexes = _sample_indexes(len(aligned_test_points), max_points)
    points = np.asarray(aligned_test_points)[indexes]
    errors = np.asarray(distances)[indexes]
    bounds = _bounds(points[:, :2])
    scale = max(float(np.percentile(errors, 95)), threshold, 1e-9)
    elements: list[str] = []
    for point, error in zip(points[:, :2], errors, strict=True):
        x, y = _project(point, bounds)
        fraction = float(np.clip(error / scale, 0.0, 1.0))
        color = _heat_color(fraction)
        radius = 2.0 if error > threshold else 1.55
        elements.append(
            f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius:.2f}" '
            f'fill="{color}" fill-opacity=".80"/>'
        )
    description = (
        "Top-down aligned test cloud colored by nearest-neighbor deviation. "
        "Cool colors indicate smaller deviations; warm colors indicate larger deviations."
    )
    return _svg_shell("".join(elements), description)


def _sample(points: np.ndarray, maximum: int) -> np.ndarray:
    xyz = np.asarray(points)
    return xyz[_sample_indexes(len(xyz), maximum)]


def _sample_indexes(length: int, maximum: int) -> np.ndarray:
    if length <= maximum:
        return np.arange(length)
    return np.linspace(0, length - 1, maximum, dtype=np.int64)


def _bounds(points_2d: np.ndarray) -> tuple[float, float, float, float]:
    minimum = np.min(points_2d, axis=0)
    maximum = np.max(points_2d, axis=0)
    span = np.maximum(maximum - minimum, 1e-9)
    padding = span * 0.04
    return (
        float(minimum[0] - padding[0]),
        float(maximum[0] + padding[0]),
        float(minimum[1] - padding[1]),
        float(maximum[1] + padding[1]),
    )


def _project(
    point: np.ndarray,
    bounds: tuple[float, float, float, float],
) -> tuple[float, float]:
    min_x, max_x, min_y, max_y = bounds
    x = 28.0 + (float(point[0]) - min_x) / (max_x - min_x) * 844.0
    y = 472.0 - (float(point[1]) - min_y) / (max_y - min_y) * 444.0
    return x, y


def _circles(
    points_2d: np.ndarray,
    bounds: tuple[float, float, float, float],
    color: str,
    opacity: float,
    radius: float,
) -> str:
    elements = []
    for point in points_2d:
        x, y = _project(point, bounds)
        elements.append(
            f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius}" '
            f'fill="{color}" fill-opacity="{opacity}"/>'
        )
    return "".join(elements)


def _heat_color(fraction: float) -> str:
    stops = (
        (0.00, (34, 211, 238)),
        (0.40, (74, 222, 128)),
        (0.70, (250, 204, 21)),
        (1.00, (244, 63, 94)),
    )
    for (lower, start), (upper, end) in zip(stops, stops[1:], strict=True):
        if fraction <= upper:
            ratio = (fraction - lower) / (upper - lower)
            rgb = tuple(round(a + (b - a) * ratio) for a, b in zip(start, end, strict=True))
            return f"rgb({rgb[0]},{rgb[1]},{rgb[2]})"
    return "rgb(244,63,94)"


def _svg_shell(elements: str, description: str) -> str:
    return (
        '<svg class="cloud-view" viewBox="0 0 900 500" role="img" '
        f'aria-label="{html.escape(description, quote=True)}" '
        'xmlns="http://www.w3.org/2000/svg">'
        '<rect width="900" height="500" rx="18" fill="#0d1117"/>'
        '<path d="M28 250H872M450 28V472" stroke="#243041" stroke-width="1"/>'
        f"{elements}</svg>"
    )
