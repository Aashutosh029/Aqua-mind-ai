"""
Reporting utility for the ML preprocessing pipeline.
"""

from dataclasses import dataclass
from typing import Dict, List, Any


@dataclass
class PreprocessingReport:
    """
    Data container for preprocessing execution metrics and statistics.
    """
    dataset_name: str
    rows_before: int
    rows_after: int
    columns: List[str]
    missing_removed: int
    duplicates_removed: int
    output_file: str
    execution_time: float
    status: str

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert the report to a dictionary with standardized keys.

        Returns:
            A dictionary containing the structured report metrics.
        """
        return {
            "Dataset Name": self.dataset_name,
            "Rows Before Cleaning": self.rows_before,
            "Rows After Cleaning": self.rows_after,
            "Columns": self.columns,
            "Missing Values Removed": self.missing_removed,
            "Duplicate Rows Removed": self.duplicates_removed,
            "Output File": self.output_file,
            "Execution Time": f"{self.execution_time:.4f}s",
            "Status": self.status
        }


def generate_report(
    dataset_name: str,
    rows_before: int,
    rows_after: int,
    columns: List[str],
    missing_removed: int,
    duplicates_removed: int,
    output_file: str,
    execution_time: float,
    status: str
) -> Dict[str, Any]:
    """
    Generate a standardized preprocessing report dictionary.

    Args:
        dataset_name: Name of the dataset being preprocessed.
        rows_before: Count of rows in the dataset before cleaning.
        rows_after: Count of rows in the dataset after cleaning.
        columns: List of columns in the final preprocessed dataset.
        missing_removed: Number of missing value rows or elements removed.
        duplicates_removed: Number of duplicate rows removed.
        output_file: Path where the output dataset is saved.
        execution_time: Total execution time of the pipeline in seconds.
        status: The exit status of the pipeline (e.g., "SUCCESS", "FAILED").

    Returns:
        A dictionary matching the required structured keys.
    """
    report = PreprocessingReport(
        dataset_name=dataset_name,
        rows_before=rows_before,
        rows_after=rows_after,
        columns=columns,
        missing_removed=missing_removed,
        duplicates_removed=duplicates_removed,
        output_file=output_file,
        execution_time=execution_time,
        status=status
    )
    return report.to_dict()
