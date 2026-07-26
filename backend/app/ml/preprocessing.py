"""
Data preprocessing module.

Handles data cleaning, feature engineering, scaling, and preparation
for machine learning model ingestion.
"""

import os
from typing import Any, Dict, List, Optional, Tuple, Union

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


class PreprocessingError(Exception):
    """Custom exception raised for errors during data preprocessing."""
    pass


class InvalidDataError(PreprocessingError):
    """Custom exception raised when the provided data is invalid."""
    pass


class TargetColumnNotFoundError(PreprocessingError):
    """Custom exception raised when the target column is missing from the data."""
    pass


class DataPreprocessor:
    """
    A class responsible for preprocessing raw tabular data into features 
    suitable for machine learning model training or prediction.

    Attributes:
        test_size (float): The proportion of the dataset to include in the test split.
        random_state (int): Controls the shuffling applied to the data before applying the split.
        numeric_features (List[str]): List of detected numeric column names.
        categorical_features (List[str]): List of detected categorical column names.
        preprocessor (Optional[ColumnTransformer]): The fitted scikit-learn ColumnTransformer.
    """

    def __init__(
        self, 
        test_size: float = 0.2, 
        random_state: int = 42
    ) -> None:
        """
        Initialize the DataPreprocessor.

        Args:
            test_size (float): Proportion of data to use for testing. Defaults to 0.2.
            random_state (int): Random seed for reproducibility. Defaults to 42.
        """
        self.test_size = test_size
        self.random_state = random_state
        self.numeric_features: List[str] = []
        self.categorical_features: List[str] = []
        self.preprocessor: Optional[ColumnTransformer] = None

    def load_data(self, file_path: str) -> pd.DataFrame:
        """
        Load tabular data from a CSV file.

        Args:
            file_path (str): The path to the CSV dataset file.

        Returns:
            pd.DataFrame: The loaded pandas DataFrame.

        Raises:
            PreprocessingError: If the file does not exist or cannot be read.
        """
        if not os.path.exists(file_path):
            raise PreprocessingError(f"File not found at path: {file_path}")
        
        try:
            df = pd.read_csv(file_path)
            return df
        except Exception as e:
            raise PreprocessingError(f"Failed to load data from {file_path}. Error: {str(e)}")

    def validate_dataframe(self, df: pd.DataFrame) -> None:
        """
        Validate the dataframe for common issues such as being empty.

        Args:
            df (pd.DataFrame): The dataframe to validate.

        Raises:
            InvalidDataError: If the dataframe is empty.
        """
        if df is None or df.empty:
            raise InvalidDataError("The provided dataframe is empty or None.")

    def separate_features_target(
        self, df: pd.DataFrame, target_column: str
    ) -> Tuple[pd.DataFrame, pd.Series]:
        """
        Separate the dataframe into features (X) and target (y).

        Args:
            df (pd.DataFrame): The input dataframe.
            target_column (str): The name of the target column.

        Returns:
            Tuple[pd.DataFrame, pd.Series]: A tuple containing the features DataFrame 
            and the target Series.

        Raises:
            TargetColumnNotFoundError: If the target column is not in the dataframe.
        """
        if target_column not in df.columns:
            raise TargetColumnNotFoundError(
                f"Target column '{target_column}' not found in the dataframe."
            )
            
        X = df.drop(columns=[target_column])
        y = df[target_column]
        return X, y

    def detect_numeric_columns(self, df: pd.DataFrame) -> List[str]:
        """
        Detect numeric columns in the dataframe.

        Args:
            df (pd.DataFrame): The features dataframe.

        Returns:
            List[str]: A list of numeric column names.
        """
        self.numeric_features = df.select_dtypes(include=[np.number]).columns.tolist()
        return self.numeric_features

    def detect_categorical_columns(self, df: pd.DataFrame) -> List[str]:
        """
        Detect categorical (object, category, bool) columns in the dataframe.

        Args:
            df (pd.DataFrame): The features dataframe.

        Returns:
            List[str]: A list of categorical column names.
        """
        self.categorical_features = df.select_dtypes(
            include=['object', 'category', 'bool']
        ).columns.tolist()
        return self.categorical_features

    def build_preprocessor(self) -> ColumnTransformer:
        """
        Build the scikit-learn preprocessing pipeline.

        Returns:
            ColumnTransformer: The configured ColumnTransformer.
            
        Raises:
            PreprocessingError: If numeric and categorical features have not been detected yet.
        """
        if not self.numeric_features and not self.categorical_features:
            raise PreprocessingError(
                "No features detected. Call detect_numeric_columns and "
                "detect_categorical_columns before building the preprocessor."
            )

        numeric_transformer = Pipeline(steps=[
            ('imputer', SimpleImputer(strategy='mean')),
            ('scaler', StandardScaler())
        ])

        categorical_transformer = Pipeline(steps=[
            ('imputer', SimpleImputer(strategy='most_frequent')),
            ('onehot', OneHotEncoder(handle_unknown='ignore', sparse_output=False))
        ])

        transformers = []
        if self.numeric_features:
            transformers.append(('num', numeric_transformer, self.numeric_features))
        if self.categorical_features:
            transformers.append(('cat', categorical_transformer, self.categorical_features))

        self.preprocessor = ColumnTransformer(transformers=transformers)
        return self.preprocessor

    def split_dataset(
        self, X: pd.DataFrame, y: Union[pd.Series, np.ndarray]
    ) -> Tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
        """
        Split the dataset into training and testing sets.

        Args:
            X (pd.DataFrame): The features.
            y (Union[pd.Series, np.ndarray]): The target variable.

        Returns:
            Tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]: 
            X_train, X_test, y_train, y_test splits.
        """
        return train_test_split(
            X, y, test_size=self.test_size, random_state=self.random_state
        )

    def fit_transform(self, X_train: pd.DataFrame) -> pd.DataFrame:
        """
        Fit the preprocessor to the training data and transform it.

        Args:
            X_train (pd.DataFrame): The training features.

        Returns:
            pd.DataFrame: The transformed training features.

        Raises:
            PreprocessingError: If the preprocessor has not been built.
        """
        if self.preprocessor is None:
            self.build_preprocessor()
            
        if self.preprocessor is None:
            raise PreprocessingError("Preprocessor could not be built.")

        transformed_data = self.preprocessor.fit_transform(X_train)
        
        feature_names = []
        if self.numeric_features:
            feature_names.extend(self.numeric_features)
        if self.categorical_features:
            cat_transformer = self.preprocessor.named_transformers_.get('cat')
            if cat_transformer is not None:
                ohe = cat_transformer.named_steps['onehot']
                cat_names = ohe.get_feature_names_out(self.categorical_features)
                feature_names.extend(cat_names)
                
        if hasattr(transformed_data, 'toarray'):
            transformed_data = transformed_data.toarray()
            
        if transformed_data.shape[1] == len(feature_names):
            return pd.DataFrame(transformed_data, columns=feature_names, index=X_train.index)
        else:
            return pd.DataFrame(transformed_data, index=X_train.index)

    def transform(self, X_test: pd.DataFrame) -> pd.DataFrame:
        """
        Transform the test or unseen data using the fitted preprocessor.

        Args:
            X_test (pd.DataFrame): The data to transform.

        Returns:
            pd.DataFrame: The transformed features.

        Raises:
            PreprocessingError: If the preprocessor has not been fitted yet.
        """
        if self.preprocessor is None:
            raise PreprocessingError("The preprocessor must be fitted before calling transform.")

        transformed_data = self.preprocessor.transform(X_test)
        
        feature_names = []
        if self.numeric_features:
            feature_names.extend(self.numeric_features)
        if self.categorical_features:
            cat_transformer = self.preprocessor.named_transformers_.get('cat')
            if cat_transformer is not None:
                ohe = cat_transformer.named_steps['onehot']
                cat_names = ohe.get_feature_names_out(self.categorical_features)
                feature_names.extend(cat_names)

        if hasattr(transformed_data, 'toarray'):
            transformed_data = transformed_data.toarray()

        if transformed_data.shape[1] == len(feature_names):
            return pd.DataFrame(transformed_data, columns=feature_names, index=X_test.index)
        else:
            return pd.DataFrame(transformed_data, index=X_test.index)

    def save_preprocessor(self, path: str) -> None:
        """
        Save the fitted preprocessor to disk.

        Args:
            path (str): The file path where the preprocessor should be saved.

        Raises:
            PreprocessingError: If the preprocessor is not fitted or saving fails.
        """
        if self.preprocessor is None:
            raise PreprocessingError("No fitted preprocessor to save.")
            
        try:
            os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
            state = {
                'preprocessor': self.preprocessor,
                'numeric_features': self.numeric_features,
                'categorical_features': self.categorical_features
            }
            joblib.dump(state, path)
        except Exception as e:
            raise PreprocessingError(f"Failed to save preprocessor to {path}. Error: {str(e)}")

    def load_preprocessor(self, path: str) -> None:
        """
        Load a fitted preprocessor from disk.

        Args:
            path (str): The file path from where to load the preprocessor.

        Raises:
            PreprocessingError: If the file does not exist or loading fails.
        """
        if not os.path.exists(path):
            raise PreprocessingError(f"Preprocessor file not found at path: {path}")
            
        try:
            loaded = joblib.load(path)
            if isinstance(loaded, dict) and 'preprocessor' in loaded:
                self.preprocessor = loaded['preprocessor']
                self.numeric_features = loaded.get('numeric_features', [])
                self.categorical_features = loaded.get('categorical_features', [])
            else:
                # Backward compatibility: support loading legacy raw ColumnTransformer files
                self.preprocessor = loaded
                self.numeric_features = []
                self.categorical_features = []
        except Exception as e:
            raise PreprocessingError(f"Failed to load preprocessor from {path}. Error: {str(e)}")
