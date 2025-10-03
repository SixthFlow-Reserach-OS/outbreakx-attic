"""
Unit tests for data_cleaner module
"""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from data_cleaner import DataCleaner


@pytest.fixture
def sample_messy_data():
    """Create sample messy data for testing"""
    data = {
        'patient_id': ['P001', 'P002', 'P003', 'P001', None],  # Duplicate and missing
        'timestamp': ['2024-01-01 10:00:00', '01/02/2024', None, '2024-01-03', '2024-01-04'],
        'age': [25, 30, -5, 150, 200],  # Invalid ages
        'severity': ['mild', 'Moderate', 'SEVERE', None, 'critical'],  # Inconsistent case
        'latitude': [6.9271, 0.0, 100, 6.85, None],  # Invalid and missing
        'longitude': [79.8612, 0.0, 200, 79.87, None]
    }
    return pd.DataFrame(data)


class TestDataCleaner:
    """Test DataCleaner class"""

    def test_initialization(self):
        """Test DataCleaner initialization"""
        cleaner = DataCleaner()
        assert cleaner is not None
        assert cleaner.config is not None

    def test_remove_duplicates(self, sample_messy_data):
        """Test duplicate removal"""
        cleaner = DataCleaner()

        # Add an actual duplicate row for testing
        df_with_dupes = pd.concat([sample_messy_data, sample_messy_data.iloc[[0]]], ignore_index=True)

        df_clean = cleaner._remove_duplicates(df_with_dupes)

        # Should have removed one duplicate
        assert len(df_clean) < len(df_with_dupes)

    def test_clean_text_fields(self, sample_messy_data):
        """Test text field cleaning"""
        cleaner = DataCleaner()
        df_clean = cleaner._clean_text_fields(sample_messy_data)

        # Check that severity is title-cased
        assert df_clean['severity'].iloc[0] == 'Mild'

    def test_clean_coordinates(self, sample_messy_data):
        """Test coordinate cleaning"""
        cleaner = DataCleaner()
        df_clean = cleaner._clean_coordinates(sample_messy_data)

        # Should remove invalid coordinates
        assert all(df_clean['latitude'] >= -90)
        assert all(df_clean['latitude'] <= 90)
        assert all(df_clean['longitude'] >= -180)
        assert all(df_clean['longitude'] <= 180)

    def test_clean_numeric_ranges(self, sample_messy_data):
        """Test numeric range cleaning"""
        cleaner = DataCleaner()
        df_clean = cleaner._clean_numeric_ranges(sample_messy_data)

        # Should remove invalid ages
        assert all(df_clean['age'] >= 0)
        assert all(df_clean['age'] <= 150)

    def test_full_cleaning_pipeline(self, sample_messy_data):
        """Test complete cleaning pipeline"""
        cleaner = DataCleaner()
        df_clean = cleaner.clean_data(sample_messy_data)

        # Cleaned data should have fewer rows
        assert len(df_clean) <= len(sample_messy_data)

        # All required validations should pass
        if len(df_clean) > 0:
            assert all(df_clean['latitude'].notna())
            assert all(df_clean['longitude'].notna())

    def test_cleaning_log(self, sample_messy_data):
        """Test that cleaning operations are logged"""
        cleaner = DataCleaner()
        cleaner.clean_data(sample_messy_data)

        log = cleaner.get_cleaning_log()
        assert len(log) > 0
        assert any('Starting cleaning' in entry for entry in log)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
