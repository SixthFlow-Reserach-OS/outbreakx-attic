"""
Data Validator Module
Validates outbreak data against schema and business rules
"""

import pandas as pd
import numpy as np
import json
from typing import Dict, List, Tuple, Optional
from datetime import datetime
from pathlib import Path
import jsonschema


class DataValidator:
    """Validates outbreak data quality and schema compliance"""

    def __init__(self, schema_path: Optional[str] = None):
        """
        Initialize validator with optional custom schema

        Args:
            schema_path: Path to JSON schema file (optional)
        """
        self.schema = self._load_schema(schema_path)
        self.validation_errors = []
        self.validation_warnings = []

    def _load_schema(self, schema_path: Optional[str] = None) -> Dict:
        """Load validation schema from file or use default"""
        if schema_path and Path(schema_path).exists():
            with open(schema_path, 'r') as f:
                return json.load(f)
        else:
            # Use default schema from config directory
            default_schema = Path(__file__).parent / 'config' / 'schema.json'
            if default_schema.exists():
                with open(default_schema, 'r') as f:
                    return json.load(f)

        # Fallback minimal schema
        return {
            "required": ["patient_id", "timestamp", "latitude", "longitude"]
        }

    def validate_dataframe(self, df: pd.DataFrame) -> Tuple[bool, Dict]:
        """
        Validate entire dataframe

        Args:
            df: Pandas DataFrame to validate

        Returns:
            Tuple of (is_valid, validation_report)
        """
        self.validation_errors = []
        self.validation_warnings = []

        # Check required columns
        self._validate_required_columns(df)

        # Validate data types
        self._validate_data_types(df)

        # Validate coordinates
        self._validate_coordinates(df)

        # Validate timestamps
        self._validate_timestamps(df)

        # Validate numeric ranges
        self._validate_numeric_ranges(df)

        # Check for duplicates
        self._check_duplicates(df)

        # Check for missing values
        self._check_missing_values(df)

        # Generate report
        report = self._generate_validation_report(df)

        is_valid = len(self.validation_errors) == 0

        return is_valid, report

    def _validate_required_columns(self, df: pd.DataFrame):
        """Check that all required columns are present"""
        required = self.schema.get('required', [])
        missing_cols = [col for col in required if col not in df.columns]

        if missing_cols:
            self.validation_errors.append({
                'type': 'missing_columns',
                'severity': 'error',
                'message': f"Missing required columns: {missing_cols}",
                'columns': missing_cols
            })

    def _validate_data_types(self, df: pd.DataFrame):
        """Validate data types match schema expectations"""
        properties = self.schema.get('properties', {})

        for col, schema_def in properties.items():
            if col not in df.columns:
                continue

            expected_type = schema_def.get('type')

            # Check numeric types
            if expected_type == 'number':
                if not pd.api.types.is_numeric_dtype(df[col]):
                    non_numeric = df[~pd.to_numeric(df[col], errors='coerce').notna()][col].head(5).tolist()
                    self.validation_errors.append({
                        'type': 'invalid_type',
                        'severity': 'error',
                        'column': col,
                        'message': f"Column '{col}' should be numeric",
                        'examples': non_numeric
                    })

            # Check integer types
            elif expected_type == 'integer':
                if not pd.api.types.is_integer_dtype(df[col]):
                    # Try to see if it's float that could be int
                    try:
                        if not all(df[col].dropna().apply(lambda x: float(x).is_integer())):
                            self.validation_warnings.append({
                                'type': 'type_mismatch',
                                'severity': 'warning',
                                'column': col,
                                'message': f"Column '{col}' should be integer"
                            })
                    except:
                        self.validation_errors.append({
                            'type': 'invalid_type',
                            'severity': 'error',
                            'column': col,
                            'message': f"Column '{col}' should be integer"
                        })

    def _validate_coordinates(self, df: pd.DataFrame):
        """Validate geographic coordinates"""
        if 'latitude' in df.columns:
            # Check latitude range
            invalid_lat = df[(df['latitude'] < -90) | (df['latitude'] > 90)]
            if len(invalid_lat) > 0:
                self.validation_errors.append({
                    'type': 'invalid_coordinates',
                    'severity': 'error',
                    'column': 'latitude',
                    'message': f"Found {len(invalid_lat)} records with invalid latitude (must be -90 to 90)",
                    'count': len(invalid_lat),
                    'examples': invalid_lat.head(3).to_dict('records')
                })

        if 'longitude' in df.columns:
            # Check longitude range
            invalid_lon = df[(df['longitude'] < -180) | (df['longitude'] > 180)]
            if len(invalid_lon) > 0:
                self.validation_errors.append({
                    'type': 'invalid_coordinates',
                    'severity': 'error',
                    'column': 'longitude',
                    'message': f"Found {len(invalid_lon)} records with invalid longitude (must be -180 to 180)",
                    'count': len(invalid_lon),
                    'examples': invalid_lon.head(3).to_dict('records')
                })

        # Check for null island (0,0) coordinates which are often data errors
        if 'latitude' in df.columns and 'longitude' in df.columns:
            null_island = df[(df['latitude'] == 0) & (df['longitude'] == 0)]
            if len(null_island) > 0:
                self.validation_warnings.append({
                    'type': 'suspicious_coordinates',
                    'severity': 'warning',
                    'message': f"Found {len(null_island)} records at coordinates (0,0) - verify if correct",
                    'count': len(null_island)
                })

    def _validate_timestamps(self, df: pd.DataFrame):
        """Validate timestamp formats and ranges"""
        if 'timestamp' not in df.columns:
            return

        # Try to parse timestamps
        try:
            parsed_dates = pd.to_datetime(df['timestamp'], errors='coerce')
            invalid_dates = df[parsed_dates.isna() & df['timestamp'].notna()]

            if len(invalid_dates) > 0:
                self.validation_errors.append({
                    'type': 'invalid_timestamp',
                    'severity': 'error',
                    'column': 'timestamp',
                    'message': f"Found {len(invalid_dates)} records with unparseable timestamps",
                    'count': len(invalid_dates),
                    'examples': invalid_dates['timestamp'].head(5).tolist()
                })

            # Check for future dates
            future_dates = df[parsed_dates > datetime.now()]
            if len(future_dates) > 0:
                self.validation_warnings.append({
                    'type': 'future_timestamp',
                    'severity': 'warning',
                    'column': 'timestamp',
                    'message': f"Found {len(future_dates)} records with future dates",
                    'count': len(future_dates)
                })

            # Check for very old dates (likely errors)
            very_old = df[parsed_dates < pd.Timestamp('1900-01-01')]
            if len(very_old) > 0:
                self.validation_warnings.append({
                    'type': 'suspicious_timestamp',
                    'severity': 'warning',
                    'column': 'timestamp',
                    'message': f"Found {len(very_old)} records with dates before 1900",
                    'count': len(very_old)
                })

        except Exception as e:
            self.validation_errors.append({
                'type': 'timestamp_validation_error',
                'severity': 'error',
                'message': f"Error validating timestamps: {str(e)}"
            })

    def _validate_numeric_ranges(self, df: pd.DataFrame):
        """Validate numeric fields are within acceptable ranges"""
        properties = self.schema.get('properties', {})

        for col, schema_def in properties.items():
            if col not in df.columns:
                continue

            # Check minimum
            if 'minimum' in schema_def:
                min_val = schema_def['minimum']
                below_min = df[df[col] < min_val]
                if len(below_min) > 0:
                    self.validation_errors.append({
                        'type': 'range_violation',
                        'severity': 'error',
                        'column': col,
                        'message': f"Found {len(below_min)} records with {col} < {min_val}",
                        'count': len(below_min)
                    })

            # Check maximum
            if 'maximum' in schema_def:
                max_val = schema_def['maximum']
                above_max = df[df[col] > max_val]
                if len(above_max) > 0:
                    self.validation_errors.append({
                        'type': 'range_violation',
                        'severity': 'error',
                        'column': col,
                        'message': f"Found {len(above_max)} records with {col} > {max_val}",
                        'count': len(above_max)
                    })

            # Check enum values
            if 'enum' in schema_def:
                allowed_values = schema_def['enum']
                invalid_values = df[~df[col].isin(allowed_values) & df[col].notna()]
                if len(invalid_values) > 0:
                    unique_invalid = invalid_values[col].unique().tolist()
                    self.validation_errors.append({
                        'type': 'invalid_enum',
                        'severity': 'error',
                        'column': col,
                        'message': f"Found {len(invalid_values)} records with invalid {col} values",
                        'allowed_values': allowed_values,
                        'found_values': unique_invalid[:10],
                        'count': len(invalid_values)
                    })

    def _check_duplicates(self, df: pd.DataFrame):
        """Check for duplicate records"""
        # Check for duplicate patient IDs
        if 'patient_id' in df.columns:
            duplicates = df[df.duplicated(subset=['patient_id'], keep=False)]
            if len(duplicates) > 0:
                self.validation_warnings.append({
                    'type': 'duplicate_ids',
                    'severity': 'warning',
                    'column': 'patient_id',
                    'message': f"Found {len(duplicates)} duplicate patient_id records",
                    'count': len(duplicates),
                    'duplicate_ids': duplicates['patient_id'].unique().tolist()[:10]
                })

        # Check for completely duplicate rows
        complete_dupes = df[df.duplicated(keep=False)]
        if len(complete_dupes) > 0:
            self.validation_warnings.append({
                'type': 'duplicate_rows',
                'severity': 'warning',
                'message': f"Found {len(complete_dupes)} completely duplicate rows",
                'count': len(complete_dupes)
            })

    def _check_missing_values(self, df: pd.DataFrame):
        """Check for missing values in critical fields"""
        required = self.schema.get('required', [])

        for col in required:
            if col in df.columns:
                missing_count = df[col].isna().sum()
                if missing_count > 0:
                    missing_pct = (missing_count / len(df)) * 100
                    self.validation_errors.append({
                        'type': 'missing_required',
                        'severity': 'error',
                        'column': col,
                        'message': f"Required column '{col}' has {missing_count} missing values ({missing_pct:.1f}%)",
                        'count': missing_count,
                        'percentage': missing_pct
                    })

        # Warn about high missing percentages in non-required fields
        for col in df.columns:
            if col not in required:
                missing_count = df[col].isna().sum()
                if missing_count > 0:
                    missing_pct = (missing_count / len(df)) * 100
                    if missing_pct > 50:
                        self.validation_warnings.append({
                            'type': 'high_missing',
                            'severity': 'warning',
                            'column': col,
                            'message': f"Column '{col}' has high missing rate: {missing_pct:.1f}%",
                            'count': missing_count,
                            'percentage': missing_pct
                        })

    def _generate_validation_report(self, df: pd.DataFrame) -> Dict:
        """Generate comprehensive validation report"""
        report = {
            'timestamp': datetime.now().isoformat(),
            'total_records': len(df),
            'total_columns': len(df.columns),
            'columns': df.columns.tolist(),
            'is_valid': len(self.validation_errors) == 0,
            'error_count': len(self.validation_errors),
            'warning_count': len(self.validation_warnings),
            'errors': self.validation_errors,
            'warnings': self.validation_warnings,
            'summary': {
                'total_errors': len(self.validation_errors),
                'total_warnings': len(self.validation_warnings),
                'critical_issues': [e for e in self.validation_errors if e.get('severity') == 'error']
            }
        }

        return report

    def save_validation_report(self, report: Dict, output_path: str):
        """Save validation report to JSON file"""
        with open(output_path, 'w') as f:
            json.dump(report, f, indent=2)
        print(f"Validation report saved to: {output_path}")

    def print_validation_summary(self, report: Dict):
        """Print human-readable validation summary"""
        print("\n" + "="*60)
        print("DATA VALIDATION SUMMARY")
        print("="*60)
        print(f"Total Records: {report['total_records']}")
        print(f"Total Columns: {report['total_columns']}")
        print(f"Status: {'✓ VALID' if report['is_valid'] else '✗ INVALID'}")
        print(f"Errors: {report['error_count']}")
        print(f"Warnings: {report['warning_count']}")

        if report['errors']:
            print("\n" + "-"*60)
            print("ERRORS:")
            print("-"*60)
            for error in report['errors']:
                print(f"  • {error['message']}")

        if report['warnings']:
            print("\n" + "-"*60)
            print("WARNINGS:")
            print("-"*60)
            for warning in report['warnings'][:10]:  # Limit to first 10
                print(f"  • {warning['message']}")

            if len(report['warnings']) > 10:
                print(f"  ... and {len(report['warnings']) - 10} more warnings")

        print("="*60 + "\n")


if __name__ == "__main__":
    # Example usage
    print("Data Validator Module")
    print("Use this module to validate outbreak datasets against schema")
