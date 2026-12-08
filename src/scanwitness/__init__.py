"""ScanWitness public API — point-cloud evidence released by Lavaflows."""

from .comparison import ScanWitnessComparator
from .config import ComparisonConfig, KpiPluginSpec, Thresholds
from .kpis import KpiContext, KpiPlugin, KpiRegistry, ThresholdKpi
from .models import ComparisonResult, KpiResult, Severity

__all__ = [
    "ComparisonConfig",
    "ComparisonResult",
    "KpiContext",
    "KpiPlugin",
    "KpiPluginSpec",
    "KpiRegistry",
    "KpiResult",
    "ScanWitnessComparator",
    "Severity",
    "ThresholdKpi",
    "Thresholds",
]

__version__ = "0.1.0a1"
