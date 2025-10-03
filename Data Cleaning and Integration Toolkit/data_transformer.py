"""
Data Transformer Module
Transforms outbreak data between formats and standards
"""

import pandas as pd
import numpy as np
import json
from typing import Dict, List, Optional, Any
from pathlib import Path
from datetime import datetime


class DataTransformer:
    """Transforms outbreak data to various formats and standards"""

    def __init__(self):
        """Initialize the data transformer"""
        self.transform_log = []

    def to_outbreakx_format(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Transform data to OutbreakX platform standard format

        Expected format:
        - patient_id: Unique identifier
        - timestamp: ISO 8601 datetime
        - latitude/longitude: Decimal coordinates
        - age: Integer
        - severity: Standardized categories
        """
        df_transformed = df.copy()

        # Ensure required fields exist
        required_fields = ['patient_id', 'timestamp', 'latitude', 'longitude']
        missing = [f for f in required_fields if f not in df_transformed.columns]

        if missing:
            self._log(f"Warning: Missing required fields for OutbreakX format: {missing}")

        # Standardize timestamp to ISO 8601
        if 'timestamp' in df_transformed.columns:
            df_transformed['timestamp'] = pd.to_datetime(df_transformed['timestamp'], format='mixed', errors='coerce').dt.strftime('%Y-%m-%dT%H:%M:%S')

        # Ensure coordinates are float
        if 'latitude' in df_transformed.columns:
            df_transformed['latitude'] = df_transformed['latitude'].astype(float)
        if 'longitude' in df_transformed.columns:
            df_transformed['longitude'] = df_transformed['longitude'].astype(float)

        # Ensure age is integer
        if 'age' in df_transformed.columns:
            df_transformed['age'] = df_transformed['age'].astype(int)

        # Remove internal tracking columns
        internal_cols = [col for col in df_transformed.columns if col.startswith('_')]
        if internal_cols:
            df_transformed = df_transformed.drop(columns=internal_cols)

        self._log(f"Transformed to OutbreakX format: {len(df_transformed)} records")
        return df_transformed

    def to_csv(self, df: pd.DataFrame, output_path: str, include_index: bool = False):
        """Export DataFrame to CSV format"""
        df.to_csv(output_path, index=include_index)
        self._log(f"Exported {len(df)} records to CSV: {output_path}")

    def to_json(self, df: pd.DataFrame, output_path: str, orient: str = 'records'):
        """
        Export DataFrame to JSON format

        Args:
            df: Input DataFrame
            output_path: Output file path
            orient: JSON orientation ('records', 'index', 'columns', 'values')
        """
        df.to_json(output_path, orient=orient, date_format='iso', indent=2)
        self._log(f"Exported {len(df)} records to JSON: {output_path}")

    def to_geojson(self, df: pd.DataFrame, output_path: str):
        """
        Export DataFrame to GeoJSON format for mapping

        Args:
            df: Input DataFrame (must have latitude and longitude columns)
            output_path: Output file path
        """
        if 'latitude' not in df.columns or 'longitude' not in df.columns:
            self._log("Error: DataFrame must have 'latitude' and 'longitude' columns for GeoJSON export")
            return

        # Create GeoJSON structure
        features = []

        for idx, row in df.iterrows():
            # Skip rows with missing coordinates
            if pd.isna(row['latitude']) or pd.isna(row['longitude']):
                continue

            # Create feature
            feature = {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [float(row['longitude']), float(row['latitude'])]
                },
                "properties": {}
            }

            # Add all other columns as properties
            for col in df.columns:
                if col not in ['latitude', 'longitude']:
                    value = row[col]
                    # Convert to JSON-serializable types
                    if pd.isna(value):
                        feature['properties'][col] = None
                    elif isinstance(value, (np.integer, np.int64)):
                        feature['properties'][col] = int(value)
                    elif isinstance(value, (np.floating, np.float64)):
                        feature['properties'][col] = float(value)
                    elif isinstance(value, pd.Timestamp):
                        feature['properties'][col] = value.isoformat()
                    else:
                        feature['properties'][col] = str(value)

            features.append(feature)

        # Create GeoJSON FeatureCollection
        geojson = {
            "type": "FeatureCollection",
            "features": features,
            "metadata": {
                "generated": datetime.now().isoformat(),
                "total_features": len(features),
                "source": "OutbreakX Data Cleaning Toolkit"
            }
        }

        # Write to file
        with open(output_path, 'w') as f:
            json.dump(geojson, f, indent=2)

        self._log(f"Exported {len(features)} features to GeoJSON: {output_path}")

    def to_excel(self, df: pd.DataFrame, output_path: str, sheet_name: str = 'OutbreakData'):
        """Export DataFrame to Excel format"""
        df.to_excel(output_path, sheet_name=sheet_name, index=False)
        self._log(f"Exported {len(df)} records to Excel: {output_path}")

    def convert_coordinate_system(
        self,
        df: pd.DataFrame,
        from_system: str = 'WGS84',
        to_system: str = 'WGS84'
    ) -> pd.DataFrame:
        """
        Convert between coordinate systems

        Args:
            df: Input DataFrame with latitude/longitude
            from_system: Source coordinate system (default: WGS84)
            to_system: Target coordinate system (default: WGS84)

        Returns:
            DataFrame with converted coordinates
        """
        # For now, this is a placeholder for coordinate system conversion
        # In practice, you would use libraries like pyproj for actual conversions
        self._log(f"Coordinate system conversion: {from_system} -> {to_system}")

        if from_system == to_system:
            self._log("Source and target systems are the same, no conversion needed")
            return df

        # Placeholder: Add actual coordinate conversion logic here
        self._log("Note: Coordinate system conversion not fully implemented")
        return df

    def standardize_timezone(
        self,
        df: pd.DataFrame,
        target_timezone: str = 'UTC'
    ) -> pd.DataFrame:
        """
        Standardize timestamps to a specific timezone

        Args:
            df: Input DataFrame
            target_timezone: Target timezone (default: UTC)

        Returns:
            DataFrame with standardized timestamps
        """
        if 'timestamp' not in df.columns:
            self._log("No timestamp column found")
            return df

        df_tz = df.copy()

        try:
            # Parse timestamps
            df_tz['timestamp'] = pd.to_datetime(df_tz['timestamp'])

            # Localize to target timezone
            if df_tz['timestamp'].dt.tz is None:
                df_tz['timestamp'] = df_tz['timestamp'].dt.tz_localize(target_timezone)
            else:
                df_tz['timestamp'] = df_tz['timestamp'].dt.tz_convert(target_timezone)

            self._log(f"Standardized timestamps to {target_timezone}")

        except Exception as e:
            self._log(f"Error standardizing timezone: {str(e)}")

        return df_tz

    def aggregate_by_location(
        self,
        df: pd.DataFrame,
        precision: int = 2
    ) -> pd.DataFrame:
        """
        Aggregate outbreak data by location

        Args:
            df: Input DataFrame
            precision: Number of decimal places for coordinate rounding

        Returns:
            Aggregated DataFrame with case counts per location
        """
        if 'latitude' not in df.columns or 'longitude' not in df.columns:
            self._log("Missing coordinate columns for location aggregation")
            return df

        df_agg = df.copy()

        # Round coordinates to specified precision
        df_agg['lat_rounded'] = df_agg['latitude'].round(precision)
        df_agg['lon_rounded'] = df_agg['longitude'].round(precision)

        # Group by location
        aggregated = df_agg.groupby(['lat_rounded', 'lon_rounded']).agg({
            'patient_id': 'count',  # Count cases
            'age': 'mean',  # Average age
            'timestamp': ['min', 'max']  # Date range
        }).reset_index()

        # Flatten multi-level columns
        aggregated.columns = ['latitude', 'longitude', 'case_count', 'avg_age', 'first_case', 'last_case']

        self._log(f"Aggregated {len(df)} records into {len(aggregated)} location clusters")

        return aggregated

    def aggregate_by_time(
        self,
        df: pd.DataFrame,
        time_period: str = 'D'
    ) -> pd.DataFrame:
        """
        Aggregate outbreak data by time period

        Args:
            df: Input DataFrame
            time_period: Pandas time period ('D'=daily, 'W'=weekly, 'M'=monthly)

        Returns:
            Time-aggregated DataFrame
        """
        if 'timestamp' not in df.columns:
            self._log("No timestamp column found for time aggregation")
            return df

        df_time = df.copy()
        df_time['timestamp'] = pd.to_datetime(df_time['timestamp'])
        df_time.set_index('timestamp', inplace=True)

        # Aggregate by time period
        aggregated = df_time.resample(time_period).agg({
            'patient_id': 'count',  # Case count
            'age': 'mean',  # Average age
            'latitude': 'mean',  # Average latitude
            'longitude': 'mean'  # Average longitude
        }).reset_index()

        aggregated.rename(columns={'patient_id': 'case_count'}, inplace=True)

        self._log(f"Aggregated data by time period: {time_period}")

        return aggregated

    def create_summary_statistics(self, df: pd.DataFrame) -> Dict:
        """
        Generate summary statistics for the dataset

        Args:
            df: Input DataFrame

        Returns:
            Dictionary with summary statistics
        """
        summary = {
            'total_records': len(df),
            'date_range': {},
            'geographic_extent': {},
            'demographics': {},
            'severity_distribution': {}
        }

        # Date range
        if 'timestamp' in df.columns:
            timestamps = pd.to_datetime(df['timestamp'])
            summary['date_range'] = {
                'start': timestamps.min().isoformat() if not timestamps.isna().all() else None,
                'end': timestamps.max().isoformat() if not timestamps.isna().all() else None,
                'duration_days': (timestamps.max() - timestamps.min()).days if not timestamps.isna().all() else 0
            }

        # Geographic extent
        if 'latitude' in df.columns and 'longitude' in df.columns:
            summary['geographic_extent'] = {
                'min_lat': float(df['latitude'].min()) if not df['latitude'].isna().all() else None,
                'max_lat': float(df['latitude'].max()) if not df['latitude'].isna().all() else None,
                'min_lon': float(df['longitude'].min()) if not df['longitude'].isna().all() else None,
                'max_lon': float(df['longitude'].max()) if not df['longitude'].isna().all() else None
            }

        # Demographics
        if 'age' in df.columns:
            summary['demographics'] = {
                'mean_age': float(df['age'].mean()) if not df['age'].isna().all() else None,
                'median_age': float(df['age'].median()) if not df['age'].isna().all() else None,
                'min_age': int(df['age'].min()) if not df['age'].isna().all() else None,
                'max_age': int(df['age'].max()) if not df['age'].isna().all() else None
            }

        # Severity distribution
        if 'severity' in df.columns:
            severity_counts = df['severity'].value_counts().to_dict()
            summary['severity_distribution'] = severity_counts

        self._log("Generated summary statistics")
        return summary

    def _log(self, message: str):
        """Add message to transform log"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] {message}"
        self.transform_log.append(log_entry)
        print(log_entry)

    def get_transform_log(self) -> List[str]:
        """Get the transformation log"""
        return self.transform_log


if __name__ == "__main__":
    # Example usage
    print("Data Transformer Module")
    print("Use this module to transform outbreak data to various formats")
