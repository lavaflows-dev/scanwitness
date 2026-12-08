"""Generate the synthetic inputs and public sample report used in the README."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import numpy as np

from scanwitness import ComparisonConfig, ScanWitnessComparator
from scanwitness.geometry import bidirectional_distances
from scanwitness.io import load_point_cloud
from scanwitness.reporting import render_summary, write_html_report

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "examples" / "data"
OUTPUT = ROOT / "sample-report"


def main() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    reference, test = build_demo_clouds()
    reference_path = DATA / "reference.xyz"
    test_path = DATA / "test.xyz"
    np.savetxt(reference_path, reference, fmt="%.7f")
    np.savetxt(test_path, test, fmt="%.7f")

    config = ComparisonConfig.from_mapping(
        {
            "voxel_size": 0.045,
            "max_correspondence_distance": 0.22,
            "difference_threshold": 0.08,
            "report_max_points_per_cloud": 2200,
            "plugins": [
                {
                    "target": str(
                        ROOT / "examples" / "kpis" / "outlier_share.py"
                    )
                    + ":OutlierShareKpi",
                    "options": {"maximum": 0.03, "distance": 0.08},
                }
            ],
        }
    )
    result = ScanWitnessComparator(config).compare(reference_path, test_path, OUTPUT)

    public_artifacts = {
        name: str(Path("sample-report") / Path(path).name)
        for name, path in result.artifacts.items()
    }
    public_result = replace(
        result,
        reference_path="examples/data/reference.xyz",
        test_path="examples/data/test.xyz",
        output_dir="sample-report",
        report_path="sample-report/scanwitness_report.html",
        artifacts=public_artifacts,
    )
    (OUTPUT / "result.json").write_text(
        json.dumps(public_result.to_dict(), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (OUTPUT / "summary.txt").write_text(render_summary(public_result), encoding="utf-8")

    aligned = load_point_cloud(OUTPUT / "aligned_test.ply", config)
    public_reference = load_point_cloud(reference_path, config)
    forward, _ = bidirectional_distances(public_reference.points, aligned.points)
    write_html_report(
        OUTPUT / "scanwitness_report.html",
        result=public_result,
        config=config,
        reference_points=public_reference.points,
        aligned_test_points=aligned.points,
        test_to_reference_distances=forward,
    )
    print(f"{public_result.overall_status}: {OUTPUT / 'scanwitness_report.html'}")


def build_demo_clouds() -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(41)
    floor = np.column_stack(
        (
            rng.uniform(-4.2, 4.2, 2600),
            rng.uniform(-3.1, 3.1, 2600),
            rng.normal(0.0, 0.004, 2600),
        )
    )
    back_wall = np.column_stack(
        (
            rng.uniform(-4.2, 4.2, 900),
            rng.normal(3.1, 0.004, 900),
            rng.uniform(0.0, 2.5, 900),
        )
    )
    machine_left = _box_surface(rng, (-2.7, -1.4, 0.0), (-1.15, 0.1, 1.6), 1050)
    machine_right = _box_surface(rng, (0.55, 0.25, 0.0), (2.7, 1.75, 1.25), 1150)
    pillar = _box_surface(rng, (3.2, -2.2, 0.0), (3.7, -1.7, 2.4), 450)
    reference = np.vstack((floor, back_wall, machine_left, machine_right, pillar))

    angle = np.deg2rad(1.0)
    rotation = np.array(
        (
            (np.cos(angle), -np.sin(angle), 0.0),
            (np.sin(angle), np.cos(angle), 0.0),
            (0.0, 0.0, 1.0),
        )
    )
    test = reference @ rotation.T + np.array((0.045, -0.032, 0.014))
    test += rng.normal(0.0, 0.0045, test.shape)
    changed = np.flatnonzero(
        (reference[:, 0] > 1.8)
        & (reference[:, 1] > 0.6)
        & (reference[:, 2] > 0.65)
    )
    selected = rng.choice(changed, size=min(75, len(changed)), replace=False)
    test[selected, 2] += rng.uniform(0.095, 0.15, len(selected))
    return reference, test


def _box_surface(
    rng: np.random.Generator,
    minimum: tuple[float, float, float],
    maximum: tuple[float, float, float],
    count: int,
) -> np.ndarray:
    low = np.asarray(minimum)
    high = np.asarray(maximum)
    points = rng.uniform(low, high, (count, 3))
    faces = rng.integers(0, 6, count)
    for axis in range(3):
        points[faces == axis * 2, axis] = low[axis]
        points[faces == axis * 2 + 1, axis] = high[axis]
    return points


if __name__ == "__main__":
    main()
