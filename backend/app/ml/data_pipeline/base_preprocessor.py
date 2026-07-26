"""
Abstract base preprocessor module for the ML preprocessing pipeline.
"""

import logging
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, List, Any, Optional, Union

import pandas as pd

from app.ml.data_pipeline.exceptions import (
    DataPipelineError,
    DataLoadError,
    DataSaveError,
)
from app.ml.data_pipeline.report import generate_report
from app.ml.data_pipeline.validator import DataValidator, ValidationResult


class BasePreprocessor(ABC):
    """
    Abstract base class for all dataset-specific preprocessors.

    Defines the standard workflow lifecycle: load -> validate -> clean -> transform -> validate -> save -> report.
    """

    def __init__(
        self,
        dataset_path: Union[str, Path],
        output_path: Union[str, Path],
        logger: Optional[logging.Logger] = None
    ) -> None:
        """
        Initialize the base preprocessor.

        Args:
            dataset_path: Path to the raw source dataset.
            output_path: Path where the preprocessed dataset will be saved.
            logger: Optional logger instance. Defaults to class-specific logger.
        """
        self.dataset_path = Path(dataset_path)
        self.output_path = Path(output_path)
        self.logger = logger or logging.getLogger(self.__class__.__name__)

    def load_data(self) -> pd.DataFrame:
        """
        Load dataset from the stored dataset path.
        Supports CSV, Excel, and JSON formats based on file extension.

        Returns:
            The loaded pandas DataFrame.

        Raises:
            DataLoadError: If loading fails or the file does not exist.
        """
        if not self.dataset_path.exists():
            raise DataLoadError(f"Dataset path does not exist: {self.dataset_path}")

        try:
            self.logger.info(f"Loading data from {self.dataset_path}")
            suffix = self.dataset_path.suffix.lower()
            if suffix == ".csv":
                return pd.read_csv(self.dataset_path)
            elif suffix in (".xlsx", ".xls"):
                return pd.read_excel(self.dataset_path)
            elif suffix == ".json":
                return pd.read_json(self.dataset_path)
            else:
                raise DataLoadError(f"Unsupported file format: {suffix}")
        except Exception as e:
            raise DataLoadError(f"Failed to load dataset from {self.dataset_path}: {e}") from e

    def validate_data(
        self,
        df: pd.DataFrame,
        expected_columns: Optional[List[str]] = None,
        expected_types: Optional[Dict[str, Any]] = None,
        max_null_percentage: float = 100.0
    ) -> ValidationResult:
        """
        Validate the dataset structure and quality.

        Args:
            df: DataFrame to validate.
            expected_columns: Optional list of expected column names.
            expected_types: Optional dictionary of expected column types.
            max_null_percentage: Maximum allowed null percentage.

        Returns:
            ValidationResult containing the validation results.
        """
        self.logger.info("Executing data validation checks...")
        return DataValidator.validate(
            df=df,
            expected_columns=expected_columns,
            expected_types=expected_types,
            max_null_percentage=max_null_percentage
        )

    @abstractmethod
    def clean_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Clean the dataset by handling duplicates, missing values, and anomalies.
        Must be implemented by subclasses.

        Args:
            df: The raw pandas DataFrame.

        Returns:
            The cleaned pandas DataFrame.
        """
        pass

    @abstractmethod
    def transform_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Transform the dataset by applying scaling, encoding, or feature engineering.
        Must be implemented by subclasses.

        Args:
            df: The cleaned pandas DataFrame.

        Returns:
            The transformed pandas DataFrame.
        """
        pass

    def save_data(self, df: pd.DataFrame) -> None:
        """
        Save the processed DataFrame to the output path.
        Supports CSV, Excel, and JSON formats.

        Args:
            df: The preprocessed DataFrame to save.

        Raises:
            DataSaveError: If saving fails.
        """
        try:
            self.logger.info(f"Saving preprocessed data to {self.output_path}")
            self.output_path.parent.mkdir(parents=True, exist_ok=True)
            suffix = self.output_path.suffix.lower()

            if suffix == ".csv":
                df.to_csv(self.output_path, index=False)
            elif suffix in (".xlsx", ".xls"):
                df.to_excel(self.output_path, index=False)
            elif suffix == ".json":
                df.to_json(self.output_path, orient="records", indent=4)
            else:
                raise DataSaveError(f"Unsupported save file format: {suffix}")
            self.logger.info("Data successfully saved.")
        except Exception as e:
            raise DataSaveError(f"Failed to save dataset to {self.output_path}: {e}") from e

    def generate_summary(
        self,
        rows_before: int,
        rows_after: int,
        columns: List[str],
        missing_removed: int,
        duplicates_removed: int,
        execution_time: float,
        status: str
    ) -> Dict[str, Any]:
        """
        Generate a summary report dictionary using the reporting utility.

        Args:
            rows_before: Count of rows in the dataset before cleaning.
            rows_after: Count of rows in the dataset after cleaning.
            columns: List of columns in the final dataset.
            missing_removed: Number of missing value rows or elements removed.
            duplicates_removed: Number of duplicate rows removed.
            execution_time: Total execution time of the pipeline in seconds.
            status: The exit status of the pipeline (e.g. "SUCCESS", "FAILED").

        Returns:
            A dictionary containing the structured report metrics.
        """
        dataset_name = self.dataset_path.name
        return generate_report(
            dataset_name=dataset_name,
            rows_before=rows_before,
            rows_after=rows_after,
            columns=columns,
            missing_removed=missing_removed,
            duplicates_removed=duplicates_removed,
            output_file=str(self.output_path),
            execution_time=execution_time,
            status=status
        )

    def run_pipeline(self) -> Dict[str, Any]:
        """
        Orchestrate the complete end-to-end preprocessing pipeline.

        Loads data, validates raw data, cleans it, transforms it,
        validates processed data, saves output, and generates the execution report.

        Returns:
            A dictionary containing the pipeline execution report.

        Raises:
            DataPipelineError: If any critical stage of the pipeline fails.
        """
        import time
        start_time = time.perf_counter()
        status = "SUCCESS"
        rows_before = 0
        rows_after = 0
        missing_removed = 0
        duplicates_removed = 0
        columns: List[str] = []

        try:
            self.logger.info(f"Starting pipeline execution for {self.dataset_path.name}")

            # 1. Load Data
            df = self.load_data()
            rows_before = len(df)

            # 2. Validate Raw Data
            raw_validation = self.validate_data(df)

            # 3. Clean Data
            df_cleaned = self.clean_data(df)
            rows_cleaned = len(df_cleaned)

            # 4. Transform Data
            df_transformed = self.transform_data(df_cleaned)
            rows_after = len(df_transformed)
            columns = [str(c) for c in df_transformed.columns]

            # 5. Validate Processed Data
            processed_validation = self.validate_data(df_transformed)
            if not processed_validation.is_valid:
                self.logger.warning(
                    f"Processed data validation contains warnings/errors: {processed_validation.errors}"
                )

            # Calculate actual cleaning statistics dynamically
            duplicates_removed = max(0, raw_validation.duplicate_count - processed_validation.duplicate_count)
            rows_diff = rows_before - rows_after
            missing_removed = max(0, rows_diff - duplicates_removed)

            # 6. Save Data
            self.save_data(df_transformed)

        except Exception as e:
            status = "FAILED"
            self.logger.exception(f"Pipeline failed for {self.dataset_path.name}: {e}")
            if not isinstance(e, DataPipelineError):
                raise DataPipelineError(f"Pipeline execution failed: {e}") from e
            raise
        finally:
            execution_time = time.perf_counter() - start_time
            summary = self.generate_summary(
                rows_before=rows_before,
                rows_after=rows_after,
                columns=columns,
                missing_removed=missing_removed,
                duplicates_removed=duplicates_removed,
                execution_time=execution_time,
                status=status
            )
            self.logger.info(f"Finished pipeline execution for {self.dataset_path.name}. Status: {status}")
            return summary
