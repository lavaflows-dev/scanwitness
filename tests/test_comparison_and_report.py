from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from scanwitness import ComparisonConfig, ScanWitnessComparator


def test_end_to_end_comparison_creates_evidence(tmp_path, close_cloud_pair) -> None:
    reference, test = close_cloud_pair
    reference_path = tmp_path / "reference.npy"
    test_path = tmp_path / "test.npy"
    np.save(reference_path, reference)
    np.save(test_path, test)

    result = ScanWitnessComparator().compare(
        reference_path,
        test_path,
        tmp_path / "output",
    )

    assert result.overall_status == "PASS"
    assert result.overall_pass
    assert result.metrics["fitness"] > 0.99
    for artifact in result.artifacts.values():
        assert Path(artifact).is_file()

    serialized = json.loads(Path(result.artifacts["result_json"]).read_text())
    assert serialized["overall_status"] == "PASS"
    assert serialized["kpis"]["hausdorff"]["passed"]


def test_report_is_self_contained_svg_and_branded(tmp_path, close_cloud_pair) -> None:
    reference, test = close_cloud_pair
    reference_path = tmp_path / "reference.npy"
    test_path = tmp_path / "test.npy"
    np.save(reference_path, reference)
    np.save(test_path, test)
    result = ScanWitnessComparator(
        ComparisonConfig(report_max_points_per_cloud=100)
    ).compare(reference_path, test_path, tmp_path / "report")
    markup = Path(result.report_path).read_text(encoding="utf-8")

    assert "<canvas" not in markup.lower()
    assert "<svg" in markup
    assert "Lavaflows" in markup
    assert "lavaflows.dev" in markup
    assert "data:application/octet-stream;base64," in markup
    assert "Alpha" in markup
    assert "https://cdn" not in markup


def test_custom_plugin_appears_in_report(tmp_path, close_cloud_pair) -> None:
    reference, test = close_cloud_pair
    reference_path = tmp_path / "reference.npy"
    test_path = tmp_path / "test.npy"
    np.save(reference_path, reference)
    np.save(test_path, test)
    plugin_file = tmp_path / "plugin.py"
    plugin_file.write_text(
        "from scanwitness import KpiPlugin,KpiResult,Severity\n"
        "class Count(KpiPlugin):\n"
        " kpi_id='minimum_points'; display_name='Minimum points';"
        " description='Enough evidence'\n"
        " def __init__(self, minimum=10): self.minimum=float(minimum)\n"
        " def evaluate(self,c):\n"
        "  v=float(len(c.reference_points)); return KpiResult("
        "self.kpi_id,self.display_name,self.description,v,v>=self.minimum,"
        "Severity.CRITICAL,unit='points',threshold=self.minimum,operator='>=')\n",
        encoding="utf-8",
    )
    config = ComparisonConfig.from_mapping(
        {"plugins": [{"target": f"{plugin_file}:Count", "options": {"minimum": 100}}]}
    )
    result = ScanWitnessComparator(config).compare(
        reference_path,
        test_path,
        tmp_path / "plugin-output",
    )
    assert result.kpis["minimum_points"].passed
    assert "Minimum points" in Path(result.report_path).read_text(encoding="utf-8")


def test_advisory_failure_produces_warn(tmp_path, close_cloud_pair) -> None:
    reference, test = close_cloud_pair
    test = test.copy()
    test[::5, 2] += 0.001
    reference_path = tmp_path / "reference.npy"
    test_path = tmp_path / "test.npy"
    np.save(reference_path, reference)
    np.save(test_path, test)
    config = ComparisonConfig.from_mapping(
        {
            "thresholds": {
                "min_fitness": 1.0,
                "max_inlier_rmse": 1.0,
                "max_mean_symmetric": 1e-12,
                "max_p95_symmetric": 1.0,
                "max_hausdorff": 1.0,
            }
        }
    )
    result = ScanWitnessComparator(config).compare(
        reference_path,
        test_path,
        tmp_path / "warning-output",
    )
    assert result.overall_status == "WARN"
