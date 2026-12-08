"""High-level ScanWitness comparison orchestration."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np

from .config import ComparisonConfig, KpiPluginSpec
from .geometry import (
    align_icp,
    bidirectional_distances,
    distance_metrics,
    transform_points,
    voxel_downsample,
)
from .io import load_point_cloud, write_ascii_ply
from .kpis import KpiContext, KpiPlugin, KpiRegistry, built_in_kpis
from .logging_utils import close_run_logger, create_run_logger
from .models import ComparisonResult, Severity
from .reporting import render_summary, write_html_report


class ScanWitnessComparator:
    """Reusable API for loading, registering, comparing, and reporting."""

    def __init__(
        self,
        config: ComparisonConfig | None = None,
        *,
        verbose: bool = False,
    ) -> None:
        self.config = config or ComparisonConfig()
        self.config.validate()
        self.verbose = verbose
        self.registry = KpiRegistry(built_in_kpis(self.config))
        for spec in self.config.plugins:
            self.registry.load_spec(spec)
        if self.config.load_entry_point_plugins:
            self.registry.load_entry_points()

    def register_kpi(self, plugin: KpiPlugin, *, replace: bool = False) -> None:
        """Register a KPI instance for subsequent comparisons."""

        self.registry.register(plugin, replace=replace)

    def load_kpi(
        self,
        target: str,
        *,
        options: dict[str, Any] | None = None,
        replace: bool = False,
    ) -> KpiPlugin:
        """Load a KPI from ``module:object`` or ``/path/plugin.py:object``."""

        return self.registry.load_spec(
            KpiPluginSpec(target=target, options=options or {}),
            replace=replace,
        )

    def compare(
        self,
        reference_path: str | Path,
        test_path: str | Path,
        output_dir: str | Path,
    ) -> ComparisonResult:
        """Compare two point clouds and write an auditable evidence package."""

        reference_source = Path(reference_path).expanduser().resolve()
        test_source = Path(test_path).expanduser().resolve()
        output = Path(output_dir).expanduser().resolve()
        output.mkdir(parents=True, exist_ok=True)
        logger = create_run_logger(output, verbose=self.verbose)
        try:
            logger.info("Starting ScanWitness comparison")
            reference = load_point_cloud(reference_source, self.config, logger)
            test = load_point_cloud(test_source, self.config, logger)
            logger.info(
                "Loaded %d reference points and %d test points",
                len(reference.points),
                len(test.points),
            )

            reference_registration = voxel_downsample(
                reference.points,
                self.config.voxel_size,
            )
            test_registration = voxel_downsample(test.points, self.config.voxel_size)
            alignment = align_icp(
                test_registration,
                reference_registration,
                max_correspondence_distance=self.config.max_correspondence_distance,
                max_iterations=self.config.max_icp_iterations,
                tolerance=self.config.icp_tolerance,
            )
            aligned_test = transform_points(test.points, alignment.transformation)
            test_to_reference, reference_to_test = bidirectional_distances(
                reference.points,
                aligned_test,
            )
            metrics = {
                "fitness": alignment.fitness,
                "inlier_rmse": alignment.inlier_rmse,
                **distance_metrics(test_to_reference, reference_to_test),
                "icp_iterations": float(alignment.iterations),
                "reference_points": float(len(reference.points)),
                "test_points": float(len(test.points)),
            }
            logger.info(
                "ICP completed after %d iterations; fitness=%.6f, RMSE=%.6f",
                alignment.iterations,
                alignment.fitness,
                alignment.inlier_rmse,
            )

            aligned_path = write_ascii_ply(output / "aligned_test.ply", aligned_test)
            heatmap_path = write_ascii_ply(
                output / "error_heatmap.ply",
                aligned_test,
                _distance_colors(test_to_reference, self.config.difference_threshold),
            )
            differences = aligned_test[
                test_to_reference > self.config.difference_threshold
            ]
            difference_path = write_ascii_ply(
                output / "differences_only.ply",
                differences,
                np.tile((1.0, 0.18, 0.32), (len(differences), 1)),
            )

            context = KpiContext.create(
                metrics=metrics,
                reference_points=reference.points,
                aligned_test_points=aligned_test,
                test_to_reference_distances=test_to_reference,
                reference_to_test_distances=reference_to_test,
                transformation=alignment.transformation,
                config=self.config,
                output_dir=output,
                metadata={
                    "reference_format": reference.source_format,
                    "test_format": test.source_format,
                    "icp_converged": alignment.converged,
                },
            )
            kpis = self.registry.evaluate(context)
            overall_status = _overall_status(kpis.values())
            warnings = []
            if not alignment.converged:
                warnings.append(
                    "ICP reached the iteration limit before the convergence tolerance."
                )
            if not len(differences):
                warnings.append(
                    "No aligned test points exceeded the configured difference threshold."
                )

            report_path = output / "scanwitness_report.html"
            json_path = output / "result.json"
            summary_path = output / "summary.txt"
            log_path = output / "analysis.log"
            artifacts = {
                "aligned_test": str(aligned_path),
                "error_heatmap": str(heatmap_path),
                "differences_only": str(difference_path),
                "result_json": str(json_path),
                "summary": str(summary_path),
                "analysis_log": str(log_path),
                "html_report": str(report_path),
            }
            result = ComparisonResult(
                reference_path=str(reference_source),
                test_path=str(test_source),
                output_dir=str(output),
                report_path=str(report_path),
                artifacts=artifacts,
                metrics=metrics,
                kpis=kpis,
                transformation=alignment.transformation.tolist(),
                overall_status=overall_status,
                overall_pass=overall_status == "PASS",
                warnings=tuple(warnings),
            )
            json_path.write_text(
                json.dumps(result.to_dict(), indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )
            summary_path.write_text(render_summary(result), encoding="utf-8")
            write_html_report(
                report_path,
                result=result,
                config=self.config,
                reference_points=reference.points,
                aligned_test_points=aligned_test,
                test_to_reference_distances=test_to_reference,
            )
            logger.info("Completed with status %s", overall_status)
            return result
        finally:
            close_run_logger(logger)


def _overall_status(results: Any) -> str:
    failed = [result for result in results if not result.passed]
    if not failed:
        return "PASS"
    if any(result.severity is Severity.CRITICAL for result in failed):
        return "FAIL"
    return "WARN"


def _distance_colors(distances: np.ndarray, threshold: float) -> np.ndarray:
    values = np.asarray(distances, dtype=np.float64)
    scale = max(float(np.percentile(values, 95)), threshold, 1e-9)
    fractions = np.clip(values / scale, 0.0, 1.0)
    # Cyan → green → yellow → rose, matching the inline report.
    stops = np.asarray(
        (
            (0.13, 0.83, 0.93),
            (0.29, 0.87, 0.50),
            (0.98, 0.80, 0.08),
            (0.96, 0.25, 0.37),
        )
    )
    positions = np.asarray((0.0, 0.4, 0.7, 1.0))
    colors = np.column_stack(
        [np.interp(fractions, positions, stops[:, channel]) for channel in range(3)]
    )
    return colors
