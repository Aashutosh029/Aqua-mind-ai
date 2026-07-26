"""
Soil dataset preprocessor implementation.
"""

from typing import Any, Dict, List, Optional
import pandas as pd

from app.ml.data_pipeline.base_preprocessor import BasePreprocessor
from app.ml.data_pipeline.exceptions import DataLoadError, ValidationError
from app.ml.data_pipeline.validator import ValidationResult


class SoilPreprocessor(BasePreprocessor):
    """
    Preprocessor for the soil nutrient dataset.
    """

    def load_data(self) -> pd.DataFrame:
        """
        Load raw soil dataset, skipping the first two metadata rows.

        Returns:
            The loaded raw pandas DataFrame.
        """
        self.logger.info(f"[LOAD] Loading raw soil dataset from {self.dataset_path}")
        try:
            # Skip the first 2 rows which containCycle/Scheme info metadata
            return pd.read_csv(self.dataset_path, skiprows=2)
        except Exception as e:
            raise DataLoadError(f"Failed to load soil dataset: {e}") from e

    def validate_data(
        self,
        df: pd.DataFrame,
        expected_columns: Optional[List[str]] = None,
        expected_types: Optional[Dict[str, Any]] = None,
        max_null_percentage: float = 100.0
    ) -> ValidationResult:
        """
        Validate the soil dataset structure and quality.

        Args:
            df: DataFrame to validate.
            expected_columns: Optional expected columns list.
            expected_types: Optional expected types dictionary.
            max_null_percentage: Maximum allowed null percentage.

        Returns:
            ValidationResult with detailed validation report.

        Raises:
            ValidationError: If required columns are missing, duplicates exist, or nulls remain.
        """
        self.logger.info("[VALIDATE] Starting soil dataset validation.")

        # 1. Check if dataset is empty
        if df.empty:
            error_msg = "Soil dataset is empty."
            self.logger.error(f"[VALIDATE] Validation failed: {error_msg}")
            raise ValidationError(error_msg)

        # Determine expected columns based on casing
        is_processed = "district" in df.columns or "n_high" in df.columns

        if is_processed:
            district_col = "district"
            state_col = "state"
            nutrient_cols = [
                "n_high", "n_medium", "n_low", "p_high", "p_medium", "p_low",
                "k_high", "k_medium", "k_low", "oc_high", "oc_medium", "oc_low"
            ]
        else:
            district_col = "District"
            state_col = "State"
            nutrient_cols = [
                "N_High", "N_Medium", "N_Low", "P_High", "P_Medium", "P_Low",
                "K_High", "K_Medium", "K_Low", "OC_High", "OC_Medium", "OC_Low"
            ]

        required_cols = [state_col, district_col] + nutrient_cols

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

        # 4. Check for missing values in processed data
        if is_processed:
            total_nans = df.isna().sum().sum()
            if total_nans > 0:
                error_msg = f"Soil dataset contains {total_nans} missing values after cleaning."
                self.logger.error(f"[VALIDATE] Validation failed: {error_msg}")
                raise ValidationError(error_msg)

        # 5. Check nutrient columns are numeric
        if is_processed:
            for col in nutrient_cols:
                if not pd.api.types.is_numeric_dtype(df[col]):
                    error_msg = f"Nutrient column '{col}' is not numeric."
                    self.logger.error(f"[VALIDATE] Validation failed: {error_msg}")
                    raise ValidationError(error_msg)

        # 6. Run base validator checks
        result = super().validate_data(
            df=df,
            expected_columns=expected_columns or required_cols,
            expected_types=expected_types,
            max_null_percentage=max_null_percentage
        )

        if not result.is_valid:
            self.logger.warning(f"[VALIDATE] Soil validation warnings: {result.errors}")
        else:
            self.logger.info("[VALIDATE] Soil dataset validation completed successfully.")

        return result

    def clean_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Clean the soil dataset by stripping headers, lowercasing, dropping empty
        and duplicate rows, removing leading/trailing whitespaces, imputing values,
        and correcting invalid negative counts.

        Args:
            df: Raw pandas DataFrame.

        Returns:
            Cleaned pandas DataFrame.
        """
        self.logger.info("[CLEAN] Starting soil dataset cleaning.")

        cleaned_df = df.copy()

        # 1. Strip whitespace from column names
        cleaned_df.columns = cleaned_df.columns.str.strip()

        # 2. Convert column names to lowercase with underscores
        cleaned_df.columns = cleaned_df.columns.str.lower().str.replace(" ", "_")

        # 3. Remove completely empty rows
        cleaned_df = cleaned_df.dropna(how="all")

        # 4. Remove duplicate rows
        cleaned_df = cleaned_df.drop_duplicates()

        # 5. Remove leading/trailing whitespace from string fields
        string_cols = cleaned_df.select_dtypes(include=["object", "string"]).columns
        for col in string_cols:
            cleaned_df[col] = cleaned_df[col].apply(lambda x: x.strip() if isinstance(x, str) else x)

        # 6. Normalize district names (Trim & Title Case)
        if "district" in cleaned_df.columns:
            cleaned_df["district"] = cleaned_df["district"].astype(str).str.strip().str.title()

        # 7. Convert nutrient columns to numeric and remove negative values
        nutrient_cols = [
            "n_high", "n_medium", "n_low", "p_high", "p_medium", "p_low",
            "k_high", "k_medium", "k_low", "oc_high", "oc_medium", "oc_low",
            "p_h_alkaline", "p_h_acidic", "p_h_neutral", "ec_non_saline", "ec_saline",
            "s_sufficient", "s_deficient", "fe_sufficient", "fe_deficient",
            "zn_sufficient", "zn_deficient", "cu_sufficient", "cu_deficient",
            "b_sufficient", "b_deficient", "mn_sufficient", "mn_deficient"
        ]

        for col in nutrient_cols:
            if col in cleaned_df.columns:
                cleaned_df[col] = pd.to_numeric(cleaned_df[col], errors="coerce")
                
                # Check for negative values and convert them to NaN (to be filled by median)
                if (cleaned_df[col] < 0).any():
                    cleaned_df.loc[cleaned_df[col] < 0, col] = None

        # 8. Handle missing values
        # Numeric columns -> median
        numeric_cols = cleaned_df.select_dtypes(include=["number"]).columns
        for col in numeric_cols:
            median_val = cleaned_df[col].median()
            # If median is NaN (all values NaN), fill with 0
            if pd.isna(median_val):
                median_val = 0
            cleaned_df[col] = cleaned_df[col].fillna(median_val)

        # Text columns -> fill with "Unknown"
        text_cols = cleaned_df.select_dtypes(include=["object", "string"]).columns
        for col in text_cols:
            cleaned_df[col] = cleaned_df[col].fillna("Unknown")

        self.logger.info(f"[CLEAN] Completed soil dataset cleaning. Shape: {cleaned_df.shape}")
        return cleaned_df

    def transform_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Transform the soil dataset by ensuring column numeric types.

        Args:
            df: Cleaned pandas DataFrame.

        Returns:
            Transformed pandas DataFrame.
        """
        self.logger.info("[TRANSFORM] Starting soil dataset transformation.")

        transformed_df = df.copy()

        # Ensure all columns that should be numeric are converted
        numeric_cols = transformed_df.select_dtypes(include=["number"]).columns
        for col in numeric_cols:
            transformed_df[col] = pd.to_numeric(transformed_df[col], errors="coerce")
            median_val = transformed_df[col].median()
            if pd.isna(median_val):
                median_val = 0
            transformed_df[col] = transformed_df[col].fillna(median_val)

        # Reset DataFrame index
        transformed_df = transformed_df.reset_index(drop=True)

        self.logger.info(f"[TRANSFORM] Completed soil dataset transformation. Shape: {transformed_df.shape}")
        return transformed_df

    def save_data(self, df: pd.DataFrame) -> None:
        """
        Save clean soil dataset.

        Args:
            df: Cleaned pandas DataFrame.
        """
        self.logger.info(f"[SAVE] Saving clean soil dataset to {self.output_path}")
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
            A dictionary report with SoilPreprocessor specific keys.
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

        # Map to SoilPreprocessor specific keys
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
