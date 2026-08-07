"""
Groundwater dataset preprocessor implementation.
"""

from typing import Any, Dict, List, Optional
import pandas as pd

from app.ml.data_pipeline.base_preprocessor import BasePreprocessor
from app.ml.data_pipeline.exceptions import ValidationError
from app.ml.data_pipeline.validator import ValidationResult


class GroundwaterPreprocessor(BasePreprocessor):
    """
    Preprocessor for the groundwater level telemetry datasets.
    """

    def load_data(self) -> pd.DataFrame:
        """
        Load raw groundwater dataset.

        Returns:
            The loaded raw pandas DataFrame.
        """
        self.logger.info(f"[LOAD] Loading raw groundwater dataset from {self.dataset_path}")
        return super().load_data()

    def validate_data(
        self,
        df: pd.DataFrame,
        expected_columns: Optional[List[str]] = None,
        expected_types: Optional[Dict[str, Any]] = None,
        max_null_percentage: float = 100.0
    ) -> ValidationResult:
        """
        Validate the groundwater dataset structure and quality.

        Args:
            df: DataFrame to validate.
            expected_columns: Optional expected columns list.
            expected_types: Optional expected types dictionary.
            max_null_percentage: Maximum allowed null percentage.

        Returns:
            ValidationResult with detailed validation report.

        Raises:
            ValidationError: If required columns are missing or duplicates exist.
        """
        self.logger.info("[VALIDATE] Starting groundwater dataset validation.")

        # 1. Check if dataset is empty
        if df.empty:
            error_msg = "Groundwater dataset is empty."
            self.logger.error(f"[VALIDATE] Validation failed: {error_msg}")
            raise ValidationError(error_msg)

        # Determine if we are validating raw or processed data
        is_processed = "district" in df.columns or "year" in df.columns

        if is_processed:
            district_col = "district"
            year_col = "year"
            meas_col = None
            for c in ["groundwater_level_telemetry_6_hourly_(meter)", "groundwater_level_telemetry_quadridaily_(meter)", "water_level"]:
                if c in df.columns:
                    meas_col = c
                    break
            if not meas_col:
                meas_col = "groundwater_level_telemetry_6_hourly_(meter)"
            required_cols = [district_col, year_col, meas_col]
        else:
            district_col = "District"
            date_col = "Data Acquisition Time"
            meas_col = None
            for c in ["Groundwater Level Telemetry 6 Hourly (meter)", "Groundwater Level Telemetry Quadridaily (meter)", "Water Level (m bgl)"]:
                if c in df.columns:
                    meas_col = c
                    break
            if not meas_col:
                meas_col = "Groundwater Level Telemetry 6 Hourly (meter)"
            required_cols = [district_col, date_col, meas_col]

        # 2. Verify presence of required columns
        for col in required_cols:
            if col not in df.columns:
                error_msg = f"Required column '{col}' is missing."
                self.logger.error(f"[VALIDATE] Validation failed: {error_msg}")
                raise ValidationError(error_msg)

        # 3. Check for duplicates in processed data
        if is_processed:
            if df.duplicated().any():
                error_msg = "Duplicate records remain after cleaning."
                self.logger.error(f"[VALIDATE] Validation failed: {error_msg}")
                raise ValidationError(error_msg)

        # 4. Check that groundwater measurement is numeric (or convertible)
        if is_processed:
            if not pd.api.types.is_numeric_dtype(df[meas_col]):
                error_msg = f"Measurement column '{meas_col}' is not numeric."
                self.logger.error(f"[VALIDATE] Validation failed: {error_msg}")
                raise ValidationError(error_msg)

        # 5. Run base validator checks
        result = super().validate_data(
            df=df,
            expected_columns=expected_columns or required_cols,
            expected_types=expected_types,
            max_null_percentage=max_null_percentage
        )

        if not result.is_valid:
            self.logger.warning(f"[VALIDATE] Groundwater validation warnings: {result.errors}")
        else:
            self.logger.info("[VALIDATE] Groundwater dataset validation completed successfully.")

        return result

    def clean_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Clean the groundwater dataset: remove duplicates, drop empty rows,
        standardize column names to lowercase with underscores, trim string values,
        extract year, impute missing numbers with median, fill missing text with 'Unknown',
        and normalize district names to title-case.

        Args:
            df: Raw pandas DataFrame.

        Returns:
            Cleaned pandas DataFrame.
        """
        self.logger.info("[CLEAN] Starting groundwater dataset cleaning.")

        # Make a copy to avoid SettingWithCopy warnings
        cleaned_df = df.copy()

        # 1. Strip whitespace from column names
        cleaned_df.columns = cleaned_df.columns.str.strip()

        # 2. Convert column names to lowercase with underscores
        cleaned_df.columns = cleaned_df.columns.str.lower().str.replace(" ", "_")

        # Drop unique identifier column 'slno'
        if "slno" in cleaned_df.columns:
            cleaned_df = cleaned_df.drop(columns=["slno"])

        # 3. Remove completely empty rows
        cleaned_df = cleaned_df.dropna(how="all")

        # 4. Remove duplicate rows
        cleaned_df = cleaned_df.drop_duplicates()

        # 5. Remove leading/trailing whitespace from string fields (vectorized)
        string_cols = cleaned_df.select_dtypes(include=["object", "string"]).columns
        for col in string_cols:
            cleaned_df[col] = cleaned_df[col].str.strip()

        # 6. Normalize district names (Trim & Title Case, vectorized)
        if "district" in cleaned_df.columns:
            cleaned_df["district"] = cleaned_df["district"].str.strip().str.title()

        # 7. Extract Year and Month from Date string
        if "data_acquisition_time" in cleaned_df.columns:
            # Parse date (format: 01-05-2011 08:00)
            datetime_series = pd.to_datetime(cleaned_df["data_acquisition_time"], format="%d-%m-%Y %H:%M", errors="coerce")
            cleaned_df["year"] = datetime_series.dt.year
            cleaned_df["month"] = datetime_series.dt.month
            
            # Drop rows where year/month extraction failed
            cleaned_df = cleaned_df.dropna(subset=["year", "month"])
            
            # Drop original date string column to avoid One-Hot Encoding explosion
            cleaned_df = cleaned_df.drop(columns=["data_acquisition_time"])

        # Drop constant or placeholder-only columns dynamically
        cols_to_drop = []
        for col in cleaned_df.columns:
            # Never drop the target variable
            if "groundwater_level_telemetry" in col or col == "water_level":
                continue
                
            non_nulls = cleaned_df[col].dropna()
            if len(non_nulls) == 0:
                cols_to_drop.append(col)
                continue
                
            unique_vals = non_nulls.unique()
            if len(unique_vals) <= 1:
                cols_to_drop.append(col)
                continue
                
            # Check if all unique values are placeholders
            is_placeholder_only = True
            for val in unique_vals:
                val_str = str(val).strip().lower()
                if val_str not in ('-', 'unknown', 'nan', '', 'none'):
                    is_placeholder_only = False
                    break
            if is_placeholder_only:
                cols_to_drop.append(col)
                
        if cols_to_drop:
            cleaned_df = cleaned_df.drop(columns=cols_to_drop)

        # Remove duplicate rows again after dropping identifier and timestamp columns
        cleaned_df = cleaned_df.drop_duplicates()

        # 8. Handle missing values appropriately
        # Numeric columns -> median
        numeric_cols = cleaned_df.select_dtypes(include=["number"]).columns
        for col in numeric_cols:
            median_val = cleaned_df[col].median()
            cleaned_df[col] = cleaned_df[col].fillna(median_val)

        # Text columns -> fill with "Unknown"
        text_cols = cleaned_df.select_dtypes(include=["object", "string"]).columns
        for col in text_cols:
            cleaned_df[col] = cleaned_df[col].fillna("Unknown")

        self.logger.info(f"[CLEAN] Completed groundwater dataset cleaning. Shape: {cleaned_df.shape}")
        return cleaned_df

    def transform_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Transform the groundwater dataset by ensuring correct data types.

        Args:
            df: Cleaned pandas DataFrame.

        Returns:
            Transformed pandas DataFrame.
        """
        self.logger.info("[TRANSFORM] Starting groundwater dataset transformation.")

        transformed_df = df.copy()

        # 2. Convert year and month columns to integer type
        if "year" in transformed_df.columns:
            transformed_df["year"] = transformed_df["year"].astype(int)
        if "month" in transformed_df.columns:
            transformed_df["month"] = transformed_df["month"].astype(int)

        # 3. Reset DataFrame index
        transformed_df = transformed_df.reset_index(drop=True)

        self.logger.info(f"[TRANSFORM] Completed groundwater dataset transformation. Shape: {transformed_df.shape}")
        return transformed_df

    def save_data(self, df: pd.DataFrame) -> None:
        """
        Save cleaned groundwater dataset.

        Args:
            df: Cleaned pandas DataFrame.
        """
        self.logger.info(f"[SAVE] Saving clean groundwater dataset to {self.output_path}")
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
            A dictionary report with GroundwaterPreprocessor specific keys.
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

        # Map to GroundwaterPreprocessor specific keys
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
