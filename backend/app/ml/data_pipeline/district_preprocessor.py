"""
District GeoJSON dataset preprocessor implementation.
"""

from typing import Any, Dict, List, Optional
import pandas as pd
import geopandas as gpd

from app.ml.data_pipeline.base_preprocessor import BasePreprocessor
from app.ml.data_pipeline.exceptions import DataLoadError, DataSaveError, ValidationError
from app.ml.data_pipeline.validator import ValidationResult


class DistrictPreprocessor(BasePreprocessor):
    """
    Preprocessor for the district GeoJSON spatial datasets using GeoPandas.
    """

    def load_data(self) -> gpd.GeoDataFrame:
        """
        Load raw district GeoJSON dataset.

        Returns:
            The loaded raw geopandas GeoDataFrame.

        Raises:
            DataLoadError: If loading fails or the file does not exist.
        """
        self.logger.info(f"[LOAD] Loading raw district GeoJSON from {self.dataset_path}")
        try:
            return gpd.read_file(self.dataset_path)
        except Exception as e:
            raise DataLoadError(f"Failed to load district GeoJSON from {self.dataset_path}: {e}") from e

    def validate_data(
        self,
        df: pd.DataFrame,
        expected_columns: Optional[List[str]] = None,
        expected_types: Optional[Dict[str, Any]] = None,
        max_null_percentage: float = 100.0
    ) -> ValidationResult:
        """
        Validate the district GeoDataFrame structure and spatial quality.

        Args:
            df: GeoDataFrame to validate.
            expected_columns: Optional expected columns list.
            expected_types: Optional expected types dictionary.
            max_null_percentage: Maximum allowed null percentage.

        Returns:
            ValidationResult with detailed validation report.

        Raises:
            ValidationError: If required columns or geometries are invalid or missing.
        """
        self.logger.info("[VALIDATE] Starting district GeoJSON validation.")

        # 1. Check if empty
        if df.empty:
            error_msg = "District GeoDataFrame is empty."
            self.logger.error(f"[VALIDATE] Validation failed: {error_msg}")
            raise ValidationError(error_msg)

        # 2. Check if geometry column exists
        if "geometry" not in df.columns:
            error_msg = "Geometry column is missing."
            self.logger.error(f"[VALIDATE] Validation failed: {error_msg}")
            raise ValidationError(error_msg)

        # 3. Check if district name column 'dtname' exists
        if "dtname" not in df.columns:
            error_msg = "District name column 'dtname' is missing."
            self.logger.error(f"[VALIDATE] Validation failed: {error_msg}")
            raise ValidationError(error_msg)

        # 4. Check for invalid geometries or null names
        invalid_geom_count = (~df.geometry.is_valid).sum()
        if invalid_geom_count > 0:
            self.logger.warning(f"[VALIDATE] Dataset contains {invalid_geom_count} invalid geometries.")

        null_names = df["dtname"].isna().sum()
        if null_names > 0:
            error_msg = f"Dataset contains {null_names} null district names."
            self.logger.error(f"[VALIDATE] Validation failed: {error_msg}")
            raise ValidationError(error_msg)

        # 5. Run base validator checks on basic attributes
        result = super().validate_data(
            df=df,
            expected_columns=["dtname", "geometry"],
            expected_types=expected_types,
            max_null_percentage=max_null_percentage
        )

        return result

    def clean_data(self, df: pd.DataFrame) -> gpd.GeoDataFrame:
        """
        Clean the district GeoDataFrame: remove duplicate district names,
        drop empty or null geometries, normalize district names to Title Case,
        and repair invalid geometries.

        Args:
            df: Raw pandas DataFrame or GeoDataFrame.

        Returns:
            Cleaned GeoDataFrame.
        """
        self.logger.info("[CLEAN] Starting district dataset cleaning.")

        # Ensure it is a GeoDataFrame copy
        if not isinstance(df, gpd.GeoDataFrame):
            gdf = gpd.GeoDataFrame(df, geometry="geometry")
        else:
            gdf = df.copy()

        # 1. Strip whitespace from column names
        gdf.columns = gdf.columns.str.strip()

        # 2. Remove duplicate district features based on name
        if "dtname" in gdf.columns:
            gdf = gdf.drop_duplicates(subset=["dtname"])

        # 3. Remove empty or null geometries
        gdf = gdf[~gdf.geometry.is_empty & gdf.geometry.notna()]

        # 4. Standardize district names (Trim & Title Case)
        if "dtname" in gdf.columns:
            gdf["dtname"] = gdf["dtname"].astype(str).str.strip().str.title()

        # 5. Fix invalid geometries using make_valid
        invalid_mask = ~gdf.geometry.is_valid
        if invalid_mask.any():
            self.logger.info(f"[CLEAN] Fixing {invalid_mask.sum()} invalid geometries using make_valid.")
            gdf.loc[invalid_mask, "geometry"] = gdf.loc[invalid_mask, "geometry"].make_valid()

        self.logger.info(f"[CLEAN] Completed district dataset cleaning. Shape: {gdf.shape}")
        return gdf

    def transform_data(self, df: pd.DataFrame) -> gpd.GeoDataFrame:
        """
        Transform the district GeoDataFrame by validating and standardizing the CRS.
        Sets to EPSG:4326 if missing, otherwise reprojects to EPSG:4326.

        Args:
            df: Cleaned GeoDataFrame.

        Returns:
            Transformed GeoDataFrame.
        """
        self.logger.info("[TRANSFORM] Starting district dataset transformation.")

        if not isinstance(df, gpd.GeoDataFrame):
            gdf = gpd.GeoDataFrame(df, geometry="geometry")
        else:
            gdf = df.copy()

        # 1. Standardize CRS to EPSG:4326
        if gdf.crs is None:
            self.logger.info("[TRANSFORM] CRS is missing. Setting to EPSG:4326")
            gdf = gdf.set_crs(epsg=4326)
        else:
            self.logger.info(f"[TRANSFORM] Converting CRS from {gdf.crs} to EPSG:4326")
            gdf = gdf.to_crs(epsg=4326)

        # 2. Reset GeoDataFrame index
        gdf = gdf.reset_index(drop=True)

        self.logger.info(f"[TRANSFORM] Completed district dataset transformation. Shape: {gdf.shape}")
        return gdf

    def save_data(self, df: pd.DataFrame) -> None:
        """
        Save clean district GeoJSON dataset.

        Args:
            df: Processed GeoDataFrame.

        Raises:
            DataSaveError: If saving fails.
        """
        self.logger.info(f"[SAVE] Saving clean district GeoJSON to {self.output_path}")
        try:
            self.output_path.parent.mkdir(parents=True, exist_ok=True)
            if isinstance(df, gpd.GeoDataFrame):
                df.to_file(self.output_path, driver="GeoJSON")
            else:
                gdf = gpd.GeoDataFrame(df, geometry="geometry")
                gdf.to_file(self.output_path, driver="GeoJSON")
            self.logger.info("District GeoJSON successfully saved.")
        except Exception as e:
            raise DataSaveError(f"Failed to save district GeoJSON to {self.output_path}: {e}") from e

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
            rows_before: Count of features before cleaning.
            rows_after: Count of features after cleaning.
            columns: List of columns.
            missing_removed: Count of missing rows/values removed.
            duplicates_removed: Count of duplicate rows removed.
            execution_time: Pipeline run time.
            status: Status code ("SUCCESS" or "FAILED").

        Returns:
            A dictionary report with DistrictPreprocessor specific keys.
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

        # Map to DistrictPreprocessor specific keys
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
