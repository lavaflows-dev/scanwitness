from __future__ import annotations

import numpy as np

from scanwitness.cli import main
from scanwitness.robot import ScanWitnessLibrary


def _write_pair(tmp_path, close_cloud_pair):
    reference, test = close_cloud_pair
    reference_path = tmp_path / "reference.npy"
    test_path = tmp_path / "test.npy"
    np.save(reference_path, reference)
    np.save(test_path, test)
    return reference_path, test_path


def test_cli_compare(tmp_path, close_cloud_pair, capsys) -> None:
    reference, test = _write_pair(tmp_path, close_cloud_pair)
    code = main(["compare", str(reference), str(test), "-o", str(tmp_path / "cli")])
    assert code == 0
    assert "PASS:" in capsys.readouterr().out


def test_cli_lists_builtins(capsys) -> None:
    assert main(["list-kpis"]) == 0
    output = capsys.readouterr().out
    assert "fitness" in output
    assert "hausdorff" in output


def test_robot_library_keywords(tmp_path, close_cloud_pair) -> None:
    reference, test = _write_pair(tmp_path, close_cloud_pair)
    library = ScanWitnessLibrary()
    result = library.point_clouds_should_match(
        str(reference),
        str(test),
        str(tmp_path / "robot"),
    )
    assert result["overall_status"] == "PASS"
    library.last_comparison_status_should_be("pass")
    library.last_kpi_should_pass("hausdorff")
    assert library.get_last_scanwitness_report().endswith("scanwitness_report.html")
