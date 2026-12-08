"""Project-specific exceptions."""


class ScanWitnessError(Exception):
    """Base exception for expected ScanWitness failures."""


class ConfigurationError(ScanWitnessError):
    """Raised when configuration is invalid."""


class PointCloudFormatError(ScanWitnessError):
    """Raised when an input point cloud cannot be decoded safely."""


class AlignmentError(ScanWitnessError):
    """Raised when point-cloud alignment cannot produce a valid result."""


class PluginLoadError(ScanWitnessError):
    """Raised when a KPI plugin cannot be loaded or validated."""


class PluginExecutionError(ScanWitnessError):
    """Raised when a KPI plugin fails while evaluating a comparison."""
