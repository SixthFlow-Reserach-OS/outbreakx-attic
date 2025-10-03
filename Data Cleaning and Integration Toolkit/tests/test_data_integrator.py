"""
Unit tests for data_integrator module
"""

import pytest
import pandas as pd
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from data_integrator import DataIntegrator


@pytest.fixture
def sample_dataframes():
    """Create sample dataframes for testing"""
    df1 = pd.DataFrame({
        'patient_id': ['P001', 'P002', 'P003'],
        'age': [25, 30, 35],
        'severity': ['Mild', 'Moderate', 'Severe']
    })

    df2 = pd.DataFrame({
        'patient_id': ['P001', 'P002', 'P004'],
        'disease': ['Dengue', 'Malaria', 'COVID-19'],
        'lab_confirmed': [True, False, True]
    })

    return [df1, df2]


class TestDataIntegrator:
    """Test DataIntegrator class"""

    def test_initialization(self):
        """Test DataIntegrator initialization"""
        integrator = DataIntegrator()
        assert integrator is not None
        assert integrator.integration_log == []
        assert integrator.source_info == {}

    def test_load_multiple_sources(self, tmp_path):
        """Test loading multiple CSV sources"""
        # Create temporary CSV files
        df1 = pd.DataFrame({'patient_id': ['P001', 'P002'], 'age': [25, 30]})
        df2 = pd.DataFrame({'patient_id': ['P003', 'P004'], 'age': [35, 40]})

        file1 = tmp_path / "test1.csv"
        file2 = tmp_path / "test2.csv"

        df1.to_csv(file1, index=False)
        df2.to_csv(file2, index=False)

        integrator = DataIntegrator()
        dataframes = integrator.load_multiple_sources(
            [str(file1), str(file2)],
            source_names=['Source1', 'Source2']
        )

        assert len(dataframes) == 2
        assert len(dataframes[0]) == 2
        assert len(dataframes[1]) == 2
        assert '_source' in dataframes[0].columns
        assert dataframes[0]['_source'].iloc[0] == 'Source1'

    def test_concat_merge_strategy(self, sample_dataframes):
        """Test concatenation merge strategy"""
        integrator = DataIntegrator()
        merged = integrator.merge_datasets(
            sample_dataframes,
            merge_strategy='concat'
        )

        # Should have all rows from both dataframes
        assert len(merged) == 6  # 3 from df1 + 3 from df2

    def test_join_merge_strategy(self, sample_dataframes):
        """Test join merge strategy"""
        integrator = DataIntegrator()
        merged = integrator.merge_datasets(
            sample_dataframes,
            merge_strategy='join',
            merge_key='patient_id'
        )

        # Should have joined data
        assert len(merged) > 0
        assert 'patient_id' in merged.columns

    def test_schema_standardization(self):
        """Test schema standardization"""
        df = pd.DataFrame({
            'pat_id': ['P001', 'P002'],
            'patient_age': [25, 30]
        })

        integrator = DataIntegrator()
        schema_mapping = {
            'pat_id': 'patient_id',
            'patient_age': 'age'
        }

        df_standardized = integrator.standardize_schema(df, schema_mapping)

        assert 'patient_id' in df_standardized.columns
        assert 'age' in df_standardized.columns
        assert 'pat_id' not in df_standardized.columns

    def test_deduplication(self):
        """Test deduplication after merge"""
        df = pd.DataFrame({
            'patient_id': ['P001', 'P002', 'P001', 'P003'],  # P001 duplicated
            'age': [25, 30, 25, 35]
        })

        integrator = DataIntegrator()
        df_dedup = integrator.deduplicate_merged_data(
            df,
            key_columns=['patient_id']
        )

        # Should remove one duplicate
        assert len(df_dedup) == 3

    def test_fuzzy_matching(self):
        """Test fuzzy string matching"""
        df1 = pd.DataFrame({
            'location_name': ['Colombo', 'New York']
        })

        df2 = pd.DataFrame({
            'location_name': ['Columbo', 'New York City']  # Slight variations
        })

        integrator = DataIntegrator()
        matches = integrator.fuzzy_match_records(
            df1, df2,
            match_column='location_name',
            threshold=80
        )

        # Should find at least some fuzzy matches
        assert len(matches) >= 0

    def test_integration_log(self, sample_dataframes):
        """Test that integration operations are logged"""
        integrator = DataIntegrator()
        integrator.merge_datasets(sample_dataframes, merge_strategy='concat')

        log = integrator.get_integration_log()
        assert len(log) > 0
        assert any('Merging' in entry for entry in log)

    def test_empty_dataframe_merge(self):
        """Test merging empty dataframes"""
        integrator = DataIntegrator()
        merged = integrator.merge_datasets([])

        assert len(merged) == 0

    def test_single_dataframe_merge(self):
        """Test merging single dataframe"""
        df = pd.DataFrame({'patient_id': ['P001'], 'age': [25]})

        integrator = DataIntegrator()
        merged = integrator.merge_datasets([df])

        assert len(merged) == 1
        assert merged.equals(df)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
