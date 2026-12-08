"""Robot Framework library for point-cloud quality gates."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .comparison import ScanWitnessComparator
from .config import ComparisonConfig
from .models import ComparisonResult


class ScanWitnessLibrary:
    """Robot Framework keywords backed by the public ScanWitness API."""

    ROBOT_LIBRARY_SCOPE = "GLOBAL"
    ROBOT_LIBRARY_VERSION = "0.1.0a1"

    def __init__(self, config: str | None = None) -> None:
        self._config = ComparisonConfig.from_json(config) if config else ComparisonConfig()
        self._comparator = ScanWitnessComparator(self._config)
        self._last_result: ComparisonResult | None = None

    def load_scanwitness_configuration(self, config: str) -> None:
        """Load a JSON configuration for subsequent comparisons."""

        self._config = ComparisonConfig.from_json(config)
        self._comparator = ScanWitnessComparator(self._config)

    def register_scanwitness_kpi(
        self,
        target: str,
        replace: bool = False,
        **options: Any,
    ) -> str:
        """Load a KPI plugin target and return its KPI id."""

        plugin = self._comparator.load_kpi(
            target,
            options=options,
            replace=_as_bool(replace),
        )
        return plugin.kpi_id

    def compare_point_clouds(
        self,
        reference: str,
        test: str,
        output_dir: str,
    ) -> dict[str, Any]:
        """Compare point clouds, write artifacts, and return a result dictionary."""

        self._last_result = self._comparator.compare(reference, test, output_dir)
        return self._last_result.to_dict()

    def point_clouds_should_match(
        self,
        reference: str,
        test: str,
        output_dir: str,
        allow_warnings: bool = False,
    ) -> dict[str, Any]:
        """Compare clouds and fail unless the result satisfies the requested policy."""

        result = self.compare_point_clouds(reference, test, output_dir)
        status = str(result["overall_status"])
        accepted = status == "PASS" or (_as_bool(allow_warnings) and status == "WARN")
        if not accepted:
            raise AssertionError(
                f"Point clouds did not satisfy the quality policy: {status}. "
                f"Report: {result['report_path']}"
            )
        return result

    def last_comparison_status_should_be(self, expected: str) -> None:
        """Assert the overall status from the most recent comparison."""

        result = self._require_last_result()
        actual = result.overall_status
        if actual.upper() != expected.upper():
            raise AssertionError(f"Expected comparison status {expected}, got {actual}")

    def last_kpi_should_pass(self, kpi_id: str) -> None:
        """Assert that a named KPI passed in the most recent comparison."""

        result = self._require_last_result()
        if kpi_id not in result.kpis:
            raise AssertionError(
                f"Unknown KPI {kpi_id!r}; available: {', '.join(result.kpis)}"
            )
        if not result.kpis[kpi_id].passed:
            raise AssertionError(f"KPI {kpi_id!r} failed; report: {result.report_path}")

    def get_last_comparison_result(self) -> dict[str, Any]:
        """Return the most recent result as a Robot-friendly dictionary."""

        return self._require_last_result().to_dict()

    def get_last_scanwitness_report(self) -> str:
        """Return the absolute report path from the most recent comparison."""

        return str(Path(self._require_last_result().report_path))

    def _require_last_result(self) -> ComparisonResult:
        if self._last_result is None:
            raise AssertionError("No ScanWitness comparison has run in this suite")
        return self._last_result


def _as_bool(value: object) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "on"}
