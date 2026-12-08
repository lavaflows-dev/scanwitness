"""Example ScanWitness KPI plugin."""

from __future__ import annotations

import numpy as np

from scanwitness import KpiContext, KpiPlugin, KpiResult, Severity


class OutlierShareKpi(KpiPlugin):
    """Fail when too many aligned test points exceed a distance."""

    kpi_id = "outlier_share"
    display_name = "Outlier share"
    description = "Share of aligned test points beyond the configured distance."

    def __init__(self, maximum: float = 0.03, distance: float = 0.08) -> None:
        self.maximum = float(maximum)
        self.distance = float(distance)

    def evaluate(self, context: KpiContext) -> KpiResult:
        value = float(np.mean(context.test_to_reference_distances > self.distance))
        return KpiResult(
            kpi_id=self.kpi_id,
            display_name=self.display_name,
            description=self.description,
            value=value,
            threshold=self.maximum,
            operator="<=",
            passed=value <= self.maximum,
            severity=Severity.CRITICAL,
            unit="ratio",
            metadata={"distance": self.distance},
        )
