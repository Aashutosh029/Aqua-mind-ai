"""
Crop dataset preprocessor implementation.
"""

from typing import Any, Dict, List, Optional
import pandas as pd

from app.ml.data_pipeline.base_preprocessor import BasePreprocessor
from app.ml.data_pipeline.exceptions import ValidationError
from app.ml.data_pipeline.validator import ValidationResult


class CropPreprocessor(BasePreprocessor):
    """
    Preprocessor for the crop recommendation dataset.
    """

    def load_data(self) -> pd.DataFrame:
        """
        Load raw crop dataset.

        Returns:
            The loaded raw pandas DataFrame.
        """
        self.logger.info(f"[LOAD] Loading raw crop dataset from {self.dataset_path}")
        return super().load_data()

    def validate_data(
        self,
        df: pd.DataFrame,
        expected_columns: Optional[List[str]] = None,
        expected_types: Optional[Dict[str, Any]] = None,
        max_null_percentage: float = 100.0
    ) -> ValidationResult:
        """
        Validate the crop dataset structure and quality.

        Args:
            df: DataFrame to validate.
            expected_columns: Optional expected columns list.
            expected_types: Optional expected types dictionary.
            max_null_percentage: Maximum allowed null percentage.

        Returns:
            ValidationResult with detailed validation report.

        Raises:
            ValidationError: If required columns are missing.
        """
        self.logger.info("[VALIDATE] Starting crop dataset validation.")

        # Determine expected columns based on capitalization
        if "n" in df.columns or "p" in df.columns or "k" in df.columns:
            required_columns = ["n", "p", "k", "temperature", "humidity", "ph", "rainfall", "label"]
        else:
            required_columns = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall", "label"]

        # 1. Verify presence of required columns
        missing_cols = [col for col in required_columns if col not in df.columns]
        if missing_cols:
            error_msg = f"Missing required crop columns: {missing_cols}"
            self.logger.error(f"[VALIDATE] Validation failed: {error_msg}")
            raise ValidationError(error_msg)

        # 2. Run standard validation
        result = super().validate_data(
            df=df,
            expected_columns=expected_columns or required_columns,
            expected_types=expected_types,
            max_null_percentage=max_null_percentage
        )

        if not result.is_valid:
            self.logger.warning(f"[VALIDATE] Crop dataset validation warnings: {result.errors}")
        else:
            self.logger.info("[VALIDATE] Crop dataset validation completed successfully.")

        return result

    def clean_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Clean the crop dataset by removing duplicates, completely empty rows,
        standardizing column names, stripping string values, and filling missing values.

        Args:
            df: Raw pandas DataFrame.

        Returns:
            Cleaned pandas DataFrame.
        """
        self.logger.info("[CLEAN] Starting crop dataset cleaning.")

        # Make a copy to avoid SettingWithCopy warnings
        cleaned_df = df.copy()

        # 1. Strip whitespace from column names
        cleaned_df.columns = cleaned_df.columns.str.strip()

        # 2. Standardize column names to lowercase with underscores
        cleaned_df.columns = cleaned_df.columns.str.lower().str.replace(" ", "_")

        # 3. Remove completely empty rows
        cleaned_df = cleaned_df.dropna(how="all")

        # 4. Remove duplicate rows
        cleaned_df = cleaned_df.drop_duplicates()

        # 5. Remove leading/trailing whitespace from string values
        string_cols = cleaned_df.select_dtypes(include=["object", "string"]).columns
        for col in string_cols:
            cleaned_df[col] = cleaned_df[col].apply(lambda x: x.strip() if isinstance(x, str) else x)

        # 6. Handle missing values
        # Drop rows where label (target) is missing
        if "label" in cleaned_df.columns:
            cleaned_df = cleaned_df.dropna(subset=["label"])

        # Impute numeric columns with median values
        numeric_cols = cleaned_df.select_dtypes(include=["number"]).columns
        for col in numeric_cols:
            median_val = cleaned_df[col].median()
            cleaned_df[col] = cleaned_df[col].fillna(median_val)

        self.logger.info(f"[CLEAN] Completed crop dataset cleaning. Shape: {cleaned_df.shape}")
        return cleaned_df

    def transform_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Transform the crop dataset by ensuring data types and column ordering.

        Args:
            df: Cleaned pandas DataFrame.

        Returns:
            Transformed pandas DataFrame.
        """
        self.logger.info("[TRANSFORM] Starting crop dataset transformation.")

        transformed_df = df.copy()

        # 1. Ensure all numeric columns are numeric
        numeric_cols = ["n", "p", "k", "temperature", "humidity", "ph", "rainfall"]
        for col in numeric_cols:
            if col in transformed_df.columns:
                transformed_df[col] = pd.to_numeric(transformed_df[col], errors="coerce")
                # Fallback to column median if conversion introduced any NaN
                median_val = transformed_df[col].median()
                transformed_df[col] = transformed_df[col].fillna(median_val)

        # 2. Convert target column to string if necessary
        if "label" in transformed_df.columns:
            transformed_df["label"] = transformed_df["label"].astype(str)

        # 3. Preserve specific feature ordering
        feature_order = ["n", "p", "k", "temperature", "humidity", "ph", "rainfall", "label"]
        existing_features = [col for col in feature_order if col in transformed_df.columns]
        transformed_df = transformed_df[existing_features]

        # 4. Reset DataFrame index
        transformed_df = transformed_df.reset_index(drop=True)

        self.logger.info(f"[TRANSFORM] Completed crop dataset transformation. Shape: {transformed_df.shape}")
        return transformed_df

    def save_data(self, df: pd.DataFrame) -> None:
        """
        Save clean crop dataset.

        Args:
            df: The processed pandas DataFrame.
        """
        self.logger.info(f"[SAVE] Saving clean crop dataset to {self.output_path}")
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
            A dictionary report with CropPreprocessor specific keys.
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

        # Map to CropPreprocessor specific keys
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
