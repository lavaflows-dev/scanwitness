"""Built-in KPI plugins matching the original comparator behavior."""

from __future__ import annotations

from ..config import ComparisonConfig
from ..models import Severity
from .base import ThresholdKpi


def built_in_kpis(config: ComparisonConfig) -> list[ThresholdKpi]:
    """Create the default KPI set from validated configuration."""

    thresholds = config.thresholds
    plugins = [
        ThresholdKpi(
            kpi_id="fitness",
            display_name="Registration fitness",
            description=(
                "Share of aligned test points with a reference correspondence inside "
                "the configured ICP distance."
            ),
            metric_name="fitness",
            threshold=thresholds.min_fitness,
            comparison=">=",
            severity=Severity.ADVISORY,
            unit="ratio",
        ),
        ThresholdKpi(
            kpi_id="inlier_rmse",
            display_name="Inlier RMSE",
            description="Root-mean-square alignment error for accepted correspondences.",
            metric_name="inlier_rmse",
            threshold=thresholds.max_inlier_rmse,
            comparison="<=",
            severity=Severity.CRITICAL,
            unit="m",
        ),
        ThresholdKpi(
            kpi_id="mean_symmetric",
            display_name="Mean symmetric distance",
            description="Mean nearest-neighbor distance across both comparison directions.",
            metric_name="mean_symmetric",
            threshold=thresholds.max_mean_symmetric,
            comparison="<=",
            severity=Severity.ADVISORY,
            unit="m",
        ),
        ThresholdKpi(
            kpi_id="p95_symmetric",
            display_name="P95 symmetric distance",
            description="95th percentile of nearest-neighbor error in both directions.",
            metric_name="p95_symmetric",
            threshold=thresholds.max_p95_symmetric,
            comparison="<=",
            severity=Severity.ADVISORY,
            unit="m",
        ),
        ThresholdKpi(
            kpi_id="hausdorff",
            display_name="Hausdorff distance",
            description="Worst nearest-neighbor deviation across both cloud directions.",
            metric_name="hausdorff",
            threshold=thresholds.max_hausdorff,
            comparison="<=",
            severity=Severity.CRITICAL,
            unit="m",
        ),
    ]
    disabled = set(config.disabled_builtin_kpis)
    return [plugin for plugin in plugins if plugin.kpi_id not in disabled]
