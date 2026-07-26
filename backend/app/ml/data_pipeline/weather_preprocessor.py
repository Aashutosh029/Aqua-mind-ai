"""
Weather dataset preprocessor implementation.
"""

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Union
import pandas as pd

from app.ml.data_pipeline.base_preprocessor import BasePreprocessor
from app.ml.data_pipeline.exceptions import ValidationError
from app.ml.data_pipeline.validator import ValidationResult


class WeatherPreprocessor(BasePreprocessor):
    """
    Preprocessor for dynamic weather datasets, handling in-memory inputs and database/API schemas.
    """

    def __init__(
        self,
        dataset_path: Union[str, Path],
        output_path: Union[str, Path],
        df_input: Optional[pd.DataFrame] = None,
        logger: Optional[logging.Logger] = None
    ) -> None:
        """
        Initialize WeatherPreprocessor.

        Args:
            dataset_path: Path to the raw weather file (fallback/mock).
            output_path: Path where the preprocessed dataset will be saved.
            df_input: Optional in-memory DataFrame containing collected API weather observations.
            logger: Optional logger instance.
        """
        super().__init__(dataset_path=dataset_path, output_path=output_path, logger=logger)
        self.df_input = df_input

    def load_data(self) -> pd.DataFrame:
        """
        Load weather data. Returns the in-memory DataFrame if provided,
        otherwise falls back to reading the raw file.

        Returns:
            A pandas DataFrame with raw weather observations.
        """
        if self.df_input is not None:
            self.logger.info("[LOAD] Utilizing in-memory weather DataFrame passed during initialization.")
            return self.df_input.copy()

        self.logger.info(f"[LOAD] Loading raw weather dataset from file: {self.dataset_path}")
        return super().load_data()

    def validate_data(
        self,
        df: pd.DataFrame,
        expected_columns: Optional[List[str]] = None,
        expected_types: Optional[Dict[str, Any]] = None,
        max_null_percentage: float = 100.0
    ) -> ValidationResult:
        """
        Validate the weather dataset structure and quality.

        Args:
            df: DataFrame to validate.
            expected_columns: Optional expected columns list.
            expected_types: Optional expected types dictionary.
            max_null_percentage: Maximum allowed null percentage.

        Returns:
            ValidationResult with detailed validation report.

        Raises:
            ValidationError: If required columns or formats are invalid or missing.
        """
        self.logger.info("[VALIDATE] Starting weather dataset validation.")

        # 1. Verify dataset not empty
        if df.empty:
            error_msg = "Weather dataset is empty."
            self.logger.error(f"[VALIDATE] Validation failed: {error_msg}")
            raise ValidationError(error_msg)

        # Standard required columns
        required_cols = ["datetime", "temperature", "humidity", "rainfall", "wind_speed"]

        # 2. Verify required columns exist (case-insensitively for raw data support)
        is_processed = "datetime" in df.columns
        if not is_processed:
            # Check lowercase conversion mapping of columns
            lowercase_cols = [str(c).lower().strip().replace(" ", "_") for c in df.columns]
            missing_cols = [col for col in required_cols if col not in lowercase_cols]
            if missing_cols:
                error_msg = f"Missing required weather columns: {missing_cols}"
                self.logger.error(f"[VALIDATE] Validation failed: {error_msg}")
                raise ValidationError(error_msg)
        else:
            missing_cols = [col for col in required_cols if col not in df.columns]
            if missing_cols:
                error_msg = f"Missing required weather columns: {missing_cols}"
                self.logger.error(f"[VALIDATE] Validation failed: {error_msg}")
                raise ValidationError(error_msg)

        # 3. Processed-only checks (post-cleaning and transformation)
        if is_processed:
            # Duplicate observations check
            if df.duplicated().any():
                error_msg = "Duplicate observations remain after cleaning."
                self.logger.error(f"[VALIDATE] Validation failed: {error_msg}")
                raise ValidationError(error_msg)

            # Datetime dtype validation
            if not pd.api.types.is_datetime64_any_dtype(df["datetime"]):
                error_msg = "Column 'datetime' is not valid pandas datetime."
                self.logger.error(f"[VALIDATE] Validation failed: {error_msg}")
                raise ValidationError(error_msg)

            # Numeric validation
            numeric_cols = ["temperature", "humidity", "rainfall", "wind_speed"]
            for col in numeric_cols:
                if col in df.columns:
                    if not pd.api.types.is_numeric_dtype(df[col]):
                        error_msg = f"Column '{col}' is not numeric."
                        self.logger.error(f"[VALIDATE] Validation failed: {error_msg}")
                        raise ValidationError(error_msg)

        # 4. Run base validator checks
        result = super().validate_data(
            df=df,
            expected_columns=expected_columns or required_cols,
            expected_types=expected_types,
            max_null_percentage=max_null_percentage
        )

        if not result.is_valid:
            self.logger.warning(f"[VALIDATE] Weather validation warnings: {result.errors}")
        else:
            self.logger.info("[VALIDATE] Weather dataset validation completed successfully.")

        return result

    def clean_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Clean the weather dataset: remove duplicate observations, completely empty rows,
        standardize column names, trim string inputs, handle missing values, and remove
        impossible weather records.

        Args:
            df: Raw weather DataFrame.

        Returns:
            Cleaned weather DataFrame.
        """
        self.logger.info("[CLEAN] Starting weather dataset cleaning.")

        cleaned_df = df.copy()

        # 1. Strip whitespace from column names
        cleaned_df.columns = cleaned_df.columns.astype(str).str.strip()

        # 2. Standardize column names (lowercase with underscores)
        cleaned_df.columns = cleaned_df.columns.str.lower().str.replace(" ", "_")

        # 3. Remove completely empty rows
        cleaned_df = cleaned_df.dropna(how="all")

        # 4. Remove duplicate observations
        cleaned_df = cleaned_df.drop_duplicates()

        # 5. Remove leading/trailing whitespace from string fields
        string_cols = cleaned_df.select_dtypes(include=["object", "string"]).columns
        for col in string_cols:
            cleaned_df[col] = cleaned_df[col].apply(lambda x: x.strip() if isinstance(x, str) else x)

        # 6. Remove impossible weather values
        # Humidity must be between 0 and 100% (or be NaN)
        if "humidity" in cleaned_df.columns:
            cleaned_df = cleaned_df[((cleaned_df["humidity"] >= 0) & (cleaned_df["humidity"] <= 100)) | cleaned_df["humidity"].isna()]
            
        # Rainfall must be non-negative (or be NaN)
        if "rainfall" in cleaned_df.columns:
            cleaned_df = cleaned_df[(cleaned_df["rainfall"] >= 0) | cleaned_df["rainfall"].isna()]

        # Temperature must be within realistic limits (-50C to 60C) (or be NaN)
        if "temperature" in cleaned_df.columns:
            cleaned_df = cleaned_df[((cleaned_df["temperature"] >= -50) & (cleaned_df["temperature"] <= 60)) | cleaned_df["temperature"].isna()]

        # 7. Handle missing values
        # Numeric columns -> median
        numeric_cols = cleaned_df.select_dtypes(include=["number"]).columns
        for col in numeric_cols:
            median_val = cleaned_df[col].median()
            if pd.isna(median_val):
                median_val = 0.0
            cleaned_df[col] = cleaned_df[col].fillna(median_val)

        # Text columns -> fill with "Unknown"
        text_cols = cleaned_df.select_dtypes(include=["object", "string"]).columns
        for col in text_cols:
            cleaned_df[col] = cleaned_df[col].fillna("Unknown")

        self.logger.info(f"[CLEAN] Completed weather dataset cleaning. Shape: {cleaned_df.shape}")
        return cleaned_df

    def transform_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Transform weather fields: convert measurements to float type, parse datetime
        column, reset index, and enforce feature layout.

        Args:
            df: Cleaned weather DataFrame.

        Returns:
            Transformed weather DataFrame.
        """
        self.logger.info("[TRANSFORM] Starting weather dataset transformation.")

        transformed_df = df.copy()

        # 1. Convert datetime to pandas datetime
        if "datetime" in transformed_df.columns:
            transformed_df["datetime"] = pd.to_datetime(transformed_df["datetime"], errors="coerce")
            # Drop rows where datetime parsing failed
            transformed_df = transformed_df.dropna(subset=["datetime"])

        # 2. Convert weather measurement columns to float dtype
        numeric_cols = ["temperature", "humidity", "rainfall", "wind_speed"]
        for col in numeric_cols:
            if col in transformed_df.columns:
                transformed_df[col] = pd.to_numeric(transformed_df[col], errors="coerce").astype(float)
                # Fill coerced NaNs
                median_val = transformed_df[col].median()
                if pd.isna(median_val):
                    median_val = 0.0
                transformed_df[col] = transformed_df[col].fillna(median_val)

        # 3. Preserve column ordering
        feature_order = ["datetime", "temperature", "humidity", "rainfall", "wind_speed"]
        existing_features = [col for col in feature_order if col in transformed_df.columns]
        transformed_df = transformed_df[existing_features]

        # 4. Reset DataFrame index
        transformed_df = transformed_df.reset_index(drop=True)

        self.logger.info(f"[TRANSFORM] Completed weather dataset transformation. Shape: {transformed_df.shape}")
        return transformed_df

    def save_data(self, df: pd.DataFrame) -> None:
        """
        Save cleaned weather dataset.

        Args:
            df: Cleaned pandas DataFrame.
        """
        self.logger.info(f"[SAVE] Saving clean weather dataset to {self.output_path}")
        super().save_data(df)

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
        Generate execution summary report.

        Args:
            rows_before: Count of rows before cleaning.
            rows_after: Count of rows after cleaning.
            columns: List of columns.
            missing_removed: Count of missing rows/values removed.
            duplicates_removed: Count of duplicate rows removed.
            execution_time: Pipeline run time.
            status: Status code ("SUCCESS" or "FAILED").

        Returns:
            A dictionary report with WeatherPreprocessor specific keys.
        """
        self.logger.info("[REPORT] Generating preprocessing summary report.")

        base_summary = super().generate_summary(
            rows_before=rows_before,
            rows_after=rows_after,
            columns=columns,
            missing_removed=missing_removed,
            duplicates_removed=duplicates_removed,
            execution_time=execution_time,
            status=status
        )

        # Map to WeatherPreprocessor specific keys
        report = {
            "Dataset Name": base_summary["Dataset Name"],
            "Rows Before Cleaning": base_summary["Rows Before Cleaning"],
            "Rows After Cleaning": base_summary["Rows After Cleaning"],
            "Rows Removed": rows_before - rows_after,
            "Columns": base_summary["Columns"],
            "Missing Values Removed": base_summary["Missing Values Removed"],
            "Duplicate Rows Removed": base_summary["Duplicate Rows Removed"],
            "Execution Time": base_summary["Execution Time"],
            "Output Path": base_summary["Output File"],
            "Status": base_summary["Status"]
        }
        return report
