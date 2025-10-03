"""
Unit tests for data_transformer module
"""

import pytest
import pandas as pd
import json
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from data_transformer import DataTransformer


@pytest.fixture
def sample_outbreak_data():
    """Create sample outbreak data"""
    return pd.DataFrame({
        'patient_id': ['P001', 'P002', 'P003'],
        'timestamp': ['2024-01-01 10:00:00', '2024-01-02 11:00:00', '2024-01-03 12:00:00'],
        'age': [25, 30, 45],
        'severity': ['Mild', 'Moderate', 'Severe'],
        'latitude': [6.9271, 6.85, 6.92],
        'longitude': [79.8612, 79.87, 79.88]
    })


class TestDataTransformer:
    """Test DataTransformer class"""

    def test_initialization(self):
        """Test DataTransformer initialization"""
        transformer = DataTransformer()
        assert transformer is not None
        assert transformer.transform_log == []

    def test_to_outbreakx_format(self, sample_outbreak_data):
        """Test transformation to OutbreakX format"""
        transformer = DataTransformer()
        df_transformed = transformer.to_outbreakx_format(sample_outbreak_data)

        assert len(df_transformed) == 3
        assert 'patient_id' in df_transformed.columns
        assert 'timestamp' in df_transformed.columns
        assert 'latitude' in df_transformed.columns
        assert 'longitude' in df_transformed.columns

        # Check timestamp format (should be ISO 8601)
        assert 'T' in df_transformed['timestamp'].iloc[0] or ':' in df_transformed['timestamp'].iloc[0]

    def test_to_csv_export(self, sample_outbreak_data, tmp_path):
        """Test CSV export"""
        transformer = DataTransformer()
        output_file = tmp_path / "test_output.csv"

        transformer.to_csv(sample_outbreak_data, str(output_file))

        assert output_file.exists()

        # Verify can be read back
        df_read = pd.read_csv(output_file)
        assert len(df_read) == 3

    def test_to_json_export(self, sample_outbreak_data, tmp_path):
        """Test JSON export"""
        transformer = DataTransformer()
        output_file = tmp_path / "test_output.json"

        transformer.to_json(sample_outbreak_data, str(output_file))

        assert output_file.exists()

        # Verify valid JSON
        with open(output_file, 'r') as f:
            data = json.load(f)
        assert len(data) == 3

    def test_to_geojson_export(self, sample_outbreak_data, tmp_path):
        """Test GeoJSON export"""
        transformer = DataTransformer()
        output_file = tmp_path / "test_output.geojson"

        transformer.to_geojson(sample_outbreak_data, str(output_file))

        assert output_file.exists()

        # Verify valid GeoJSON
        with open(output_file, 'r') as f:
            geojson = json.load(f)

        assert geojson['type'] == 'FeatureCollection'
        assert 'features' in geojson
        assert len(geojson['features']) == 3

        # Check first feature structure
        feature = geojson['features'][0]
        assert feature['type'] == 'Feature'
        assert feature['geometry']['type'] == 'Point'
        assert 'coordinates' in feature['geometry']
        assert 'properties' in feature

    def test_to_excel_export(self, sample_outbreak_data, tmp_path):
        """Test Excel export"""
        transformer = DataTransformer()
        output_file = tmp_path / "test_output.xlsx"

        transformer.to_excel(sample_outbreak_data, str(output_file))

        assert output_file.exists()

        # Verify can be read back
        df_read = pd.read_excel(output_file)
        assert len(df_read) == 3

    def test_aggregate_by_location(self, sample_outbreak_data):
        """Test location-based aggregation"""
        transformer = DataTransformer()
        df_aggregated = transformer.aggregate_by_location(sample_outbreak_data, precision=1)

        # Should group nearby coordinates
        assert len(df_aggregated) <= len(sample_outbreak_data)
        assert 'case_count' in df_aggregated.columns
        assert 'avg_age' in df_aggregated.columns

    def test_aggregate_by_time(self, sample_outbreak_data):
        """Test time-based aggregation"""
        transformer = DataTransformer()
        df_aggregated = transformer.aggregate_by_time(sample_outbreak_data, time_period='D')

        assert 'case_count' in df_aggregated.columns
        assert 'timestamp' in df_aggregated.columns

    def test_create_summary_statistics(self, sample_outbreak_data):
        """Test summary statistics generation"""
        transformer = DataTransformer()
        summary = transformer.create_summary_statistics(sample_outbreak_data)

        assert 'total_records' in summary
        assert summary['total_records'] == 3
        assert 'date_range' in summary
        assert 'geographic_extent' in summary
        assert 'demographics' in summary

    def test_standardize_timezone(self, sample_outbreak_data):
        """Test timezone standardization"""
        transformer = DataTransformer()
        df_tz = transformer.standardize_timezone(sample_outbreak_data, target_timezone='UTC')

        assert 'timestamp' in df_tz.columns
        # Timestamps should be timezone-aware or standardized

    def test_transform_log(self, sample_outbreak_data):
        """Test that transformations are logged"""
        transformer = DataTransformer()
        transformer.to_outbreakx_format(sample_outbreak_data)

        log = transformer.get_transform_log()
        assert len(log) > 0

    def test_geojson_with_missing_coordinates(self, tmp_path):
        """Test GeoJSON export handles missing coordinates"""
        df = pd.DataFrame({
            'patient_id': ['P001', 'P002', 'P003'],
            'latitude': [6.9271, None, 6.92],  # Missing coordinate
            'longitude': [79.8612, 79.87, None]
        })

        transformer = DataTransformer()
        output_file = tmp_path / "test_output.geojson"

        transformer.to_geojson(df, str(output_file))

        # Should create file and skip records with missing coordinates
        with open(output_file, 'r') as f:
            geojson = json.load(f)

        # Should only have 1 valid feature (P001)
        assert len(geojson['features']) == 1

    def test_coordinate_validation(self):
        """Test that invalid coordinates are handled"""
        df = pd.DataFrame({
            'patient_id': ['P001'],
            'timestamp': ['2024-01-01'],
            'latitude': [100],  # Invalid
            'longitude': [200]  # Invalid
        })

        transformer = DataTransformer()
        df_transformed = transformer.to_outbreakx_format(df)

        # Should still transform without crashing
        assert len(df_transformed) == 1


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
