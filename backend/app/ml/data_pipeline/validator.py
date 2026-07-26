"""
Data validation module for the ML preprocessing pipeline.
"""

import re
from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Optional, Any, Union
import pandas as pd


@dataclass
class ValidationResult:
    """
    Structured results of dataset validation.
    """
    is_valid: bool
    shape: Tuple[int, int]
    is_empty: bool
    missing_count: int
    null_percentages: Dict[str, float]
    duplicate_count: int
    invalid_columns: List[str]
    invalid_data_types: Dict[str, str]  # col_name -> description of mismatch
    errors: List[str] = field(default_factory=list)


class DataValidator:
    """
    Reusable validator to perform check on pandas DataFrames before and after preprocessing.
    """

    @staticmethod
    def validate(
        df: pd.DataFrame,
        expected_columns: Optional[List[str]] = None,
        expected_types: Optional[Dict[str, Any]] = None,
        max_null_percentage: float = 100.0
    ) -> ValidationResult:
        """
        Validate a pandas DataFrame for empty data, missing values, duplicates,
        invalid columns, and invalid data types.

        Args:
            df: The pandas DataFrame to validate.
            expected_columns: Optional list of expected column names.
            expected_types: Optional dictionary mapping columns to expected python/numpy types
                            or type strings (e.g., "numeric", "int", "float", "object").
            max_null_percentage: Maximum allowed null percentage for any column to be valid.

        Returns:
            A ValidationResult object containing structured check results.
        """
        errors: List[str] = []
        is_empty = df.empty
        shape = df.shape

        if is_empty:
            errors.append("Dataset is empty.")
            return ValidationResult(
                is_valid=False,
                shape=shape,
                is_empty=True,
                missing_count=0,
                null_percentages={},
                duplicate_count=0,
                invalid_columns=[],
                invalid_data_types={},
                errors=errors
            )

        # 1. Missing values and null percentages
        missing_count = int(df.isna().sum().sum())
        null_percentages = (df.isna().sum() / len(df) * 100).to_dict()

        # Check if any column exceeds maximum allowed null percentage
        for col, pct in null_percentages.items():
            if pct > max_null_percentage:
                errors.append(f"Column '{col}' exceeds maximum allowed null percentage: {pct:.2f}% > {max_null_percentage}%")

        # 2. Duplicate rows
        duplicate_count = int(df.duplicated().sum())
        if duplicate_count > 0:
            errors.append(f"Dataset contains {duplicate_count} duplicate rows.")

        # 3. Invalid column names
        invalid_columns: List[str] = []
        # Check standard naming constraints: must be string, alphanumeric and underscores, cannot start with a number
        column_pattern = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]*$")
        for col in df.columns:
            if not isinstance(col, str):
                invalid_columns.append(str(col))
                errors.append(f"Column name '{col}' is not a string.")
            elif not column_pattern.match(col):
                invalid_columns.append(col)
                errors.append(f"Column name '{col}' contains invalid characters or starts with a digit.")

        # Check against expected columns list if provided
        if expected_columns:
            missing_cols = [col for col in expected_columns if col not in df.columns]
            unexpected_cols = [col for col in df.columns if col not in expected_columns]
            for col in missing_cols:
                errors.append(f"Missing expected column: '{col}'")
            for col in unexpected_cols:
                if col not in invalid_columns:  # Avoid duplicate warnings
                    invalid_columns.append(col)
                errors.append(f"Unexpected column found: '{col}'")

        # 4. Invalid data types
        invalid_data_types: Dict[str, str] = {}
        if expected_types:
            for col, expected_t in expected_types.items():
                if col not in df.columns:
                    continue
                actual_dtype = df[col].dtype
                
                # Check for basic categories
                if expected_t == "numeric":
                    if not pd.api.types.is_numeric_dtype(actual_dtype):
                        invalid_data_types[col] = f"Expected numeric, got {actual_dtype}"
                        errors.append(f"Column '{col}' has invalid data type: {invalid_data_types[col]}")
                elif expected_t == "int":
                    if not pd.api.types.is_integer_dtype(actual_dtype):
                        invalid_data_types[col] = f"Expected integer, got {actual_dtype}"
                        errors.append(f"Column '{col}' has invalid data type: {invalid_data_types[col]}")
                elif expected_t == "float":
                    if not pd.api.types.is_float_dtype(actual_dtype):
                        invalid_data_types[col] = f"Expected float, got {actual_dtype}"
                        errors.append(f"Column '{col}' has invalid data type: {invalid_data_types[col]}")
                elif expected_t in ("object", "str", "string"):
                    if not (pd.api.types.is_object_dtype(actual_dtype) or pd.api.types.is_string_dtype(actual_dtype)):
                        invalid_data_types[col] = f"Expected string/object, got {actual_dtype}"
                        errors.append(f"Column '{col}' has invalid data type: {invalid_data_types[col]}")
                elif expected_t == "datetime":
                    if not pd.api.types.is_datetime64_any_dtype(actual_dtype):
                        invalid_data_types[col] = f"Expected datetime, got {actual_dtype}"
                        errors.append(f"Column '{col}' has invalid data type: {invalid_data_types[col]}")
                else:
                    # Generic isinstance or type equality check
                    try:
                        # Try to check matching via instance checks or dtype names
                        if not pd.api.types.is_dtype_equal(actual_dtype, expected_t):
                            invalid_data_types[col] = f"Expected {expected_t}, got {actual_dtype}"
                            errors.append(f"Column '{col}' has invalid data type: {invalid_data_types[col]}")
                    except Exception:
                        # Fallback to string comparison of dtype representation
                        if str(expected_t) not in str(actual_dtype):
                            invalid_data_types[col] = f"Expected type representation {expected_t}, got {actual_dtype}"
                            errors.append(f"Column '{col}' has invalid data type: {invalid_data_types[col]}")

        # If no expected_types are provided, identify columns with mixed pandas dtypes
        else:
            for col in df.columns:
                # Infer type for object/mixed columns to flag mixed data types
                if df[col].dtype == "object":
                    inferred = pd.api.types.infer_dtype(df[col])
                    if inferred == "mixed" or inferred == "mixed-integer":
                        invalid_data_types[col] = f"Mixed pandas data types inferred: {inferred}"
                        errors.append(f"Column '{col}' has mixed/invalid data types.")

        is_valid = len(errors) == 0

        return ValidationResult(
            is_valid=is_valid,
            shape=shape,
            is_empty=is_empty,
            missing_count=missing_count,
            null_percentages=null_percentages,
            duplicate_count=duplicate_count,
            invalid_columns=invalid_columns,
            invalid_data_types=invalid_data_types,
            errors=errors
        )
