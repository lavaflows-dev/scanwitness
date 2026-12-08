"""Stable data models shared across ScanWitness modules and integrations."""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any

import numpy as np


class Severity(str, Enum):
    """Effect of a failed KPI on the overall verdict."""

    ADVISORY = "advisory"
    CRITICAL = "critical"


@dataclass(frozen=True)
class PointCloud:
    """In-memory point cloud with optional RGB colors."""

    points: np.ndarray
    colors: np.ndarray | None = None
    source_format: str = ""

    def __post_init__(self) -> None:
        points = np.asarray(self.points, dtype=np.float64)
        if points.ndim != 2 or points.shape[1] != 3:
            raise ValueError("Point cloud must be an N×3 array")
        if not len(points):
            raise ValueError("Point cloud contains no points")
        if not np.isfinite(points).all():
            raise ValueError("Point cloud contains NaN or infinite coordinates")
        object.__setattr__(self, "points", points)

        if self.colors is not None:
            colors = np.asarray(self.colors, dtype=np.float64)
            if colors.shape != points.shape:
                raise ValueError("Point-cloud colors must match the N×3 point array")
            object.__setattr__(self, "colors", np.clip(colors, 0.0, 1.0))


@dataclass(frozen=True)
class KpiResult:
    """Serializable result returned by one KPI plugin."""

    kpi_id: str
    display_name: str
    description: str
    value: float
    passed: bool
    severity: Severity
    unit: str = ""
    threshold: float | None = None
    operator: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.kpi_id.strip():
            raise ValueError("KPI result id cannot be empty")
        if not math.isfinite(float(self.value)):
            raise ValueError(f"KPI {self.kpi_id!r} returned a non-finite value")
        if self.threshold is not None and not math.isfinite(float(self.threshold)):
            raise ValueError(f"KPI {self.kpi_id!r} returned a non-finite threshold")
        if not isinstance(self.severity, Severity):
            object.__setattr__(self, "severity", Severity(self.severity))

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["severity"] = self.severity.value
        return data


@dataclass(frozen=True)
class ComparisonResult:
    """Public result returned by the comparison orchestration layer."""

    reference_path: str
    test_path: str
    output_dir: str
    report_path: str
    artifacts: dict[str, str]
    metrics: dict[str, float]
    kpis: dict[str, KpiResult]
    transformation: list[list[float]]
    overall_status: str
    overall_pass: bool
    warnings: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "reference_path": self.reference_path,
            "test_path": self.test_path,
            "output_dir": self.output_dir,
            "report_path": self.report_path,
            "artifacts": dict(self.artifacts),
            "metrics": dict(self.metrics),
            "kpis": {name: result.to_dict() for name, result in self.kpis.items()},
            "transformation": self.transformation,
            "overall_status": self.overall_status,
            "overall_pass": self.overall_pass,
            "warnings": list(self.warnings),
        }
