"""Public KPI plugin contract."""

from __future__ import annotations

import operator
from abc import ABC, abstractmethod
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any

import numpy as np

from ..config import ComparisonConfig
from ..models import KpiResult, Severity


@dataclass(frozen=True)
class KpiContext:
    """Read-only comparison evidence exposed to KPI plugins."""

    metrics: Mapping[str, float]
    reference_points: np.ndarray
    aligned_test_points: np.ndarray
    test_to_reference_distances: np.ndarray
    reference_to_test_distances: np.ndarray
    transformation: np.ndarray
    config: ComparisonConfig
    output_dir: Path
    metadata: Mapping[str, Any]

    @classmethod
    def create(
        cls,
        *,
        metrics: Mapping[str, float],
        reference_points: np.ndarray,
        aligned_test_points: np.ndarray,
        test_to_reference_distances: np.ndarray,
        reference_to_test_distances: np.ndarray,
        transformation: np.ndarray,
        config: ComparisonConfig,
        output_dir: Path,
        metadata: Mapping[str, Any] | None = None,
    ) -> KpiContext:
        return cls(
            metrics=MappingProxyType(dict(metrics)),
            reference_points=_read_only_copy(reference_points),
            aligned_test_points=_read_only_copy(aligned_test_points),
            test_to_reference_distances=_read_only_copy(test_to_reference_distances),
            reference_to_test_distances=_read_only_copy(reference_to_test_distances),
            transformation=_read_only_copy(transformation),
            config=config,
            output_dir=Path(output_dir),
            metadata=MappingProxyType(dict(metadata or {})),
        )


class KpiPlugin(ABC):
    """Base class for a user-defined quality check."""

    kpi_id: str
    display_name: str
    description: str

    @abstractmethod
    def evaluate(self, context: KpiContext) -> KpiResult:
        """Evaluate the comparison evidence and return one KPI result."""


class ThresholdKpi(KpiPlugin):
    """Reusable KPI that compares one computed metric with a threshold."""

    _OPERATORS = {
        "<": operator.lt,
        "<=": operator.le,
        ">": operator.gt,
        ">=": operator.ge,
    }

    def __init__(
        self,
        *,
        kpi_id: str,
        display_name: str,
        description: str,
        metric_name: str,
        threshold: float,
        comparison: str,
        severity: Severity = Severity.ADVISORY,
        unit: str = "",
    ) -> None:
        if comparison not in self._OPERATORS:
            raise ValueError(f"Unsupported KPI comparison operator: {comparison}")
        self.kpi_id = kpi_id
        self.display_name = display_name
        self.description = description
        self.metric_name = metric_name
        self.threshold = float(threshold)
        self.comparison = comparison
        self.severity = severity
        self.unit = unit

    def evaluate(self, context: KpiContext) -> KpiResult:
        if self.metric_name not in context.metrics:
            raise KeyError(
                f"KPI {self.kpi_id!r} requires missing metric {self.metric_name!r}"
            )
        value = float(context.metrics[self.metric_name])
        return KpiResult(
            kpi_id=self.kpi_id,
            display_name=self.display_name,
            description=self.description,
            value=value,
            threshold=self.threshold,
            operator=self.comparison,
            passed=bool(self._OPERATORS[self.comparison](value, self.threshold)),
            severity=self.severity,
            unit=self.unit,
            metadata={"metric_name": self.metric_name},
        )


def _read_only_copy(values: np.ndarray) -> np.ndarray:
    result = np.asarray(values).copy()
    result.setflags(write=False)
    return result
