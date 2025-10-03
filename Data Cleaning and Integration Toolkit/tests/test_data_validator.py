"""
Unit tests for data_validator module
"""

import pytest
import pandas as pd
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from data_validator import DataValidator


@pytest.fixture
def valid_data():
    """Create valid outbreak data"""
    data = {
        'patient_id': ['P001', 'P002', 'P003'],
        'timestamp': ['2024-01-01 10:00:00', '2024-01-02 11:00:00', '2024-01-03 12:00:00'],
        'age': [25, 30, 45],
        'severity': ['Mild', 'Moderate', 'Severe'],
        'latitude': [6.9271, 6.85, 6.92],
        'longitude': [79.8612, 79.87, 79.88]
    }
    return pd.DataFrame(data)


@pytest.fixture
def invalid_data():
    """Create invalid outbreak data"""
    data = {
        'patient_id': ['P001', None, 'P003'],  # Missing required field
        'timestamp': ['2024-01-01', 'invalid-date', '2024-01-03'],
        'age': [25, -5, 200],  # Invalid ages
        'severity': ['Mild', 'Unknown', 'Severe'],  # Invalid severity
        'latitude': [6.9271, 100, 6.92],  # Invalid coordinate
        'longitude': [79.8612, 79.87, 79.88]
    }
    return pd.DataFrame(data)


class TestDataValidator:
    """Test DataValidator class"""

    def test_initialization(self):
        """Test DataValidator initialization"""
        validator = DataValidator()
        assert validator is not None
        assert validator.schema is not None

    def test_validate_valid_data(self, valid_data):
        """Test validation of valid data"""
        validator = DataValidator()
        is_valid, report = validator.validate_dataframe(valid_data)

        assert is_valid is True or report['error_count'] == 0
        assert 'total_records' in report
        assert report['total_records'] == 3

    def test_validate_invalid_data(self, invalid_data):
        """Test validation of invalid data"""
        validator = DataValidator()
        is_valid, report = validator.validate_dataframe(invalid_data)

        assert is_valid is False
        assert report['error_count'] > 0

    def test_validate_missing_required_columns(self):
        """Test validation with missing required columns"""
        validator = DataValidator()
        df = pd.DataFrame({
            'patient_id': ['P001', 'P002'],
            'age': [25, 30]
            # Missing required columns: timestamp, latitude, longitude
        })

        is_valid, report = validator.validate_dataframe(df)
        assert is_valid is False
        assert any(e['type'] == 'missing_columns' for e in report['errors'])

    def test_validate_coordinates(self, invalid_data):
        """Test coordinate validation"""
        validator = DataValidator()
        validator._validate_coordinates(invalid_data)

        # Should have errors for invalid coordinates
        errors = [e for e in validator.validation_errors if e['type'] == 'invalid_coordinates']
        assert len(errors) > 0

    def test_validate_timestamps(self, invalid_data):
        """Test timestamp validation"""
        validator = DataValidator()
        validator._validate_timestamps(invalid_data)

        # Should have errors for invalid timestamps
        errors = [e for e in validator.validation_errors if e['type'] == 'invalid_timestamp']
        assert len(errors) > 0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
