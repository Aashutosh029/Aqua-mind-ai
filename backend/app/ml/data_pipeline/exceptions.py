"""
Custom exceptions for the ML preprocessing data pipeline.
"""

class DataPipelineError(Exception):
    """Base exception class for all ML data pipeline errors."""
    pass


class DataLoadError(DataPipelineError):
    """Raised when there is an error loading dataset files."""
    pass


class ValidationError(DataPipelineError):
    """Raised when data validation fails."""
    pass


class DataSaveError(DataPipelineError):
    """Raised when there is an error saving preprocessed dataset files."""
    pass
