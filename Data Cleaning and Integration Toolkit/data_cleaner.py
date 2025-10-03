"""
Data Cleaner Module
Cleans and preprocesses outbreak datasets
"""

import pandas as pd
import numpy as np
import yaml
from typing import Dict, List, Optional, Union
from pathlib import Path
from datetime import datetime
import re


class DataCleaner:
    """Cleans and preprocesses outbreak data"""

    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize cleaner with optional configuration

        Args:
            config_path: Path to YAML configuration file
        """
        self.config = self._load_config(config_path)
        self.cleaning_log = []

    def _load_config(self, config_path: Optional[str] = None) -> Dict:
        """Load cleaning configuration from YAML file"""
        if config_path and Path(config_path).exists():
            with open(config_path, 'r') as f:
                return yaml.safe_load(f)
        else:
            # Use default config
            default_config = Path(__file__).parent / 'config' / 'cleaning_config.yaml'
            if default_config.exists():
                with open(default_config, 'r') as f:
                    return yaml.safe_load(f)

        # Fallback minimal config
        return {
            'missing_values': {'strategy': 'drop'},
            'duplicates': {'keep': 'first'},
            'validation': {'coordinate_bounds': {'enabled': True}}
        }

    def clean_data(self, df: pd.DataFrame, custom_config: Optional[Dict] = None) -> pd.DataFrame:
        """
        Main cleaning pipeline

        Args:
            df: Input DataFrame
            custom_config: Optional custom configuration to override defaults

        Returns:
            Cleaned DataFrame
        """
        if custom_config:
            self.config.update(custom_config)

        original_count = len(df)
        self._log(f"Starting cleaning pipeline with {original_count} records")

        # Make a copy to avoid modifying original
        df_clean = df.copy()

        # 1. Remove duplicates
        df_clean = self._remove_duplicates(df_clean)

        # 2. Clean text fields
        df_clean = self._clean_text_fields(df_clean)

        # 3. Standardize timestamps
        df_clean = self._standardize_timestamps(df_clean)

        # 4. Validate and clean coordinates
        df_clean = self._clean_coordinates(df_clean)

        # 5. Standardize categorical values
        df_clean = self._standardize_categorical(df_clean)

        # 6. Handle missing values
        df_clean = self._handle_missing_values(df_clean)

        # 7. Validate numeric ranges
        df_clean = self._clean_numeric_ranges(df_clean)

        # 8. Detect and handle outliers
        df_clean = self._handle_outliers(df_clean)

        final_count = len(df_clean)
        removed = original_count - final_count
        self._log(f"Cleaning complete: {final_count} records ({removed} removed, {(removed/original_count)*100:.1f}%)")

        return df_clean

    def _remove_duplicates(self, df: pd.DataFrame) -> pd.DataFrame:
        """Remove duplicate records"""
        config = self.config.get('duplicates', {})
        subset = config.get('subset', None)
        keep = config.get('keep', 'first')

        original_count = len(df)

        if subset and all(col in df.columns for col in subset):
            df = df.drop_duplicates(subset=subset, keep=keep)
        else:
            df = df.drop_duplicates(keep=keep)

        removed = original_count - len(df)
        if removed > 0:
            self._log(f"Removed {removed} duplicate records")

        return df

    def _clean_text_fields(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean text fields: trim whitespace, standardize case"""
        text_config = self.config.get('text_cleaning', {})

        if text_config.get('strip_whitespace', True):
            # Strip whitespace from string columns
            for col in df.select_dtypes(include=['object']).columns:
                df[col] = df[col].str.strip() if hasattr(df[col], 'str') else df[col]

        # Standardize case for specific fields
        case_standards = text_config.get('standardize_case', {})
        for col, case_type in case_standards.items():
            if col in df.columns:
                if case_type == 'lower':
                    df[col] = df[col].str.lower()
                elif case_type == 'upper':
                    df[col] = df[col].str.upper()
                elif case_type == 'title':
                    df[col] = df[col].str.title()

        self._log("Text fields cleaned and standardized")
        return df

    def _standardize_timestamps(self, df: pd.DataFrame) -> pd.DataFrame:
        """Standardize timestamp formats"""
        if 'timestamp' not in df.columns:
            return df

        timestamp_config = self.config.get('timestamps', {})
        input_formats = timestamp_config.get('input_formats', ["%Y-%m-%d %H:%M:%S"])
        output_format = timestamp_config.get('output_format', "%Y-%m-%d %H:%M:%S")

        # Try to parse timestamps with multiple formats
        parsed_dates = None
        for fmt in input_formats:
            try:
                parsed_dates = pd.to_datetime(df['timestamp'], format=fmt, errors='coerce')
                if parsed_dates.notna().sum() > len(df) * 0.5:  # If >50% parsed successfully
                    break
            except:
                continue

        # Fallback to automatic parsing
        if parsed_dates is None or parsed_dates.notna().sum() < len(df) * 0.5:
            parsed_dates = pd.to_datetime(df['timestamp'], errors='coerce')

        # Store parsed dates
        df['timestamp'] = parsed_dates

        # Remove records with unparseable dates
        invalid_dates = df['timestamp'].isna().sum()
        if invalid_dates > 0:
            df = df.dropna(subset=['timestamp'])
            self._log(f"Removed {invalid_dates} records with invalid timestamps")

        # Format to standard output
        df['timestamp'] = df['timestamp'].dt.strftime(output_format)

        self._log("Timestamps standardized")
        return df

    def _clean_coordinates(self, df: pd.DataFrame) -> pd.DataFrame:
        """Validate and clean geographic coordinates"""
        if 'latitude' not in df.columns or 'longitude' not in df.columns:
            return df

        validation_config = self.config.get('validation', {}).get('coordinate_bounds', {})

        if not validation_config.get('enabled', True):
            return df

        original_count = len(df)

        # Basic coordinate validation
        min_lat = validation_config.get('min_lat', -90)
        max_lat = validation_config.get('max_lat', 90)
        min_lon = validation_config.get('min_lon', -180)
        max_lon = validation_config.get('max_lon', 180)

        # Convert to numeric if needed
        df['latitude'] = pd.to_numeric(df['latitude'], errors='coerce')
        df['longitude'] = pd.to_numeric(df['longitude'], errors='coerce')

        # Filter invalid coordinates
        df = df[
            (df['latitude'].notna()) &
            (df['longitude'].notna()) &
            (df['latitude'] >= min_lat) &
            (df['latitude'] <= max_lat) &
            (df['longitude'] >= min_lon) &
            (df['longitude'] <= max_lon)
        ]

        # Check for region-specific bounds if configured
        region_bounds = self.config.get('validation', {}).get('region_bounds', None)
        if region_bounds:
            df = df[
                (df['latitude'] >= region_bounds['min_lat']) &
                (df['latitude'] <= region_bounds['max_lat']) &
                (df['longitude'] >= region_bounds['min_lon']) &
                (df['longitude'] <= region_bounds['max_lon'])
            ]

        removed = original_count - len(df)
        if removed > 0:
            self._log(f"Removed {removed} records with invalid coordinates")

        return df

    def _standardize_categorical(self, df: pd.DataFrame) -> pd.DataFrame:
        """Standardize categorical values (e.g., severity levels)"""
        validation_config = self.config.get('validation', {})

        # Standardize severity if present
        if 'severity' in df.columns:
            severity_mapping = validation_config.get('severity_mapping', {})
            if severity_mapping:
                # Convert to lowercase for mapping
                df['severity'] = df['severity'].str.lower().map(
                    lambda x: severity_mapping.get(x, x) if pd.notna(x) else x
                )
                self._log("Severity levels standardized")

        return df

    def _handle_missing_values(self, df: pd.DataFrame) -> pd.DataFrame:
        """Handle missing values according to configuration"""
        missing_config = self.config.get('missing_values', {})
        strategy = missing_config.get('strategy', 'drop')
        field_strategies = missing_config.get('fields', {})

        # Handle field-specific strategies
        for field, field_config in field_strategies.items():
            if field not in df.columns:
                continue

            field_strategy = field_config.get('strategy', strategy)

            if field_strategy == 'drop':
                original_count = len(df)
                df = df.dropna(subset=[field])
                removed = original_count - len(df)
                if removed > 0:
                    self._log(f"Dropped {removed} records with missing {field}")

            elif field_strategy == 'fill':
                fill_value = field_config.get('fill_value')
                missing_count = df[field].isna().sum()

                if fill_value == 'mean':
                    df[field].fillna(df[field].mean(), inplace=True)
                elif fill_value == 'median':
                    df[field].fillna(df[field].median(), inplace=True)
                elif fill_value == 'mode':
                    df[field].fillna(df[field].mode()[0] if len(df[field].mode()) > 0 else None, inplace=True)
                else:
                    df[field].fillna(fill_value, inplace=True)

                if missing_count > 0:
                    self._log(f"Filled {missing_count} missing values in {field} with {fill_value}")

        return df

    def _clean_numeric_ranges(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean numeric fields to be within acceptable ranges"""
        validation_config = self.config.get('validation', {})

        # Age validation
        if 'age' in df.columns:
            age_range = validation_config.get('age_range', {'min': 0, 'max': 150})
            original_count = len(df)

            df['age'] = pd.to_numeric(df['age'], errors='coerce')
            df = df[
                (df['age'].notna()) &
                (df['age'] >= age_range['min']) &
                (df['age'] <= age_range['max'])
            ]

            removed = original_count - len(df)
            if removed > 0:
                self._log(f"Removed {removed} records with invalid age values")

        return df

    def _handle_outliers(self, df: pd.DataFrame) -> pd.DataFrame:
        """Detect and handle outliers"""
        outlier_config = self.config.get('outliers', {})

        if not outlier_config.get('enabled', False):
            return df

        method = outlier_config.get('method', 'iqr')
        fields = outlier_config.get('fields', [])
        action = outlier_config.get('action', 'flag')

        for field in fields:
            if field not in df.columns:
                continue

            if method == 'iqr':
                Q1 = df[field].quantile(0.25)
                Q3 = df[field].quantile(0.75)
                IQR = Q3 - Q1
                lower_bound = Q1 - 1.5 * IQR
                upper_bound = Q3 + 1.5 * IQR

                outliers = (df[field] < lower_bound) | (df[field] > upper_bound)

            elif method == 'zscore':
                z_scores = np.abs((df[field] - df[field].mean()) / df[field].std())
                outliers = z_scores > 3

            else:
                continue

            outlier_count = outliers.sum()

            if outlier_count > 0:
                if action == 'remove':
                    df = df[~outliers]
                    self._log(f"Removed {outlier_count} outliers from {field}")
                elif action == 'flag':
                    df[f'{field}_outlier'] = outliers
                    self._log(f"Flagged {outlier_count} outliers in {field}")
                elif action == 'cap':
                    if method == 'iqr':
                        df.loc[df[field] < lower_bound, field] = lower_bound
                        df.loc[df[field] > upper_bound, field] = upper_bound
                        self._log(f"Capped {outlier_count} outliers in {field}")

        return df

    def _log(self, message: str):
        """Add message to cleaning log"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] {message}"
        self.cleaning_log.append(log_entry)
        print(log_entry)

    def get_cleaning_log(self) -> List[str]:
        """Get the cleaning log"""
        return self.cleaning_log

    def save_cleaning_log(self, output_path: str):
        """Save cleaning log to file"""
        with open(output_path, 'w') as f:
            f.write('\n'.join(self.cleaning_log))
        print(f"Cleaning log saved to: {output_path}")


if __name__ == "__main__":
    # Example usage
    print("Data Cleaner Module")
    print("Use this module to clean and preprocess outbreak datasets")
