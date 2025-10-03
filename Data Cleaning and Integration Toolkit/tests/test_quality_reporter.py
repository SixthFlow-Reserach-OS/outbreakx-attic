"""
Unit tests for quality_reporter module
"""

import pytest
import pandas as pd
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from quality_reporter import QualityReporter


@pytest.fixture
def sample_quality_data():
    """Create sample data for quality testing"""
    return pd.DataFrame({
        'patient_id': ['P001', 'P002', 'P003', None, 'P005'],  # One missing
        'timestamp': ['2024-01-01 10:00:00', '2024-01-02', None, '2024-01-04', '2024-01-05'],
        'age': [25, 30, None, 45, 50],  # One missing
        'severity': ['Mild', 'Moderate', 'Severe', 'Critical', None],  # One missing
        'latitude': [6.9271, 6.85, 6.92, 6.88, 6.90],
        'longitude': [79.8612, 79.87, 79.88, 79.85, 79.86]
    })


class TestQualityReporter:
    """Test QualityReporter class"""

    def test_initialization(self, tmp_path):
        """Test QualityReporter initialization"""
        reporter = QualityReporter(output_dir=str(tmp_path))
        assert reporter is not None
        assert reporter.output_dir == tmp_path
        assert reporter.output_dir.exists()

    def test_analyze_quality(self, sample_quality_data):
        """Test quality analysis"""
        reporter = QualityReporter()
        metrics = reporter.analyze_quality(sample_quality_data)

        assert 'timestamp' in metrics
        assert 'total_records' in metrics
        assert metrics['total_records'] == 5
        assert 'completeness' in metrics
        assert 'data_types' in metrics
        assert 'uniqueness' in metrics

    def test_completeness_analysis(self, sample_quality_data):
        """Test completeness metrics"""
        reporter = QualityReporter()
        metrics = reporter.analyze_quality(sample_quality_data)

        completeness = metrics['completeness']
        assert 'by_column' in completeness
        assert 'overall_completeness' in completeness

        # Check patient_id completeness (4/5 = 80%)
        assert completeness['by_column']['patient_id']['missing'] == 1
        assert completeness['by_column']['patient_id']['complete'] == 4

    def test_data_types_analysis(self, sample_quality_data):
        """Test data type analysis"""
        reporter = QualityReporter()
        metrics = reporter.analyze_quality(sample_quality_data)

        data_types = metrics['data_types']
        assert 'type_distribution' in data_types
        assert 'column_types' in data_types

    def test_uniqueness_analysis(self, sample_quality_data):
        """Test uniqueness metrics"""
        reporter = QualityReporter()
        metrics = reporter.analyze_quality(sample_quality_data)

        uniqueness = metrics['uniqueness']
        assert 'patient_id' in uniqueness

        # All patient_ids should be unique (excluding None)
        assert uniqueness['patient_id']['unique_values'] == 4

    def test_consistency_analysis(self, sample_quality_data):
        """Test consistency checks"""
        reporter = QualityReporter()
        metrics = reporter.analyze_quality(sample_quality_data)

        consistency = metrics['consistency']
        assert 'coordinates' in consistency

        # All coordinates should be valid
        coords = consistency['coordinates']
        assert coords['valid_count'] == 5

    def test_validity_analysis(self, sample_quality_data):
        """Test validity checks"""
        reporter = QualityReporter()
        metrics = reporter.analyze_quality(sample_quality_data)

        validity = metrics['validity']

        # Check age validity
        if 'age' in validity:
            assert 'valid_count' in validity['age']
            assert 'invalid_count' in validity['age']

    def test_comparison_analysis(self, sample_quality_data):
        """Test before/after comparison"""
        df_before = sample_quality_data.copy()
        df_after = sample_quality_data.dropna()  # Clean version

        reporter = QualityReporter()
        metrics = reporter.analyze_quality(df_after, df_before)

        assert 'comparison' in metrics
        comparison = metrics['comparison']
        assert 'records_before' in comparison
        assert 'records_after' in comparison
        assert comparison['records_before'] > comparison['records_after']

    def test_generate_visualizations(self, sample_quality_data, tmp_path):
        """Test visualization generation"""
        reporter = QualityReporter(output_dir=str(tmp_path))
        visualizations = reporter.generate_visualizations(sample_quality_data, prefix='test')

        # Should generate some visualizations
        assert isinstance(visualizations, list)

        # Check that files exist
        for viz_path in visualizations:
            if viz_path:
                assert Path(viz_path).exists()
                assert Path(viz_path).suffix == '.png'

    def test_save_metrics_json(self, sample_quality_data, tmp_path):
        """Test saving metrics to JSON"""
        reporter = QualityReporter(output_dir=str(tmp_path))
        reporter.analyze_quality(sample_quality_data)

        reporter.save_metrics_json('test_metrics.json')

        metrics_file = tmp_path / 'test_metrics.json'
        assert metrics_file.exists()

        # Verify valid JSON
        import json
        with open(metrics_file, 'r') as f:
            data = json.load(f)
        assert 'total_records' in data

    def test_completeness_plot(self, sample_quality_data, tmp_path):
        """Test completeness visualization"""
        reporter = QualityReporter(output_dir=str(tmp_path))
        plot_path = reporter._create_completeness_plot(sample_quality_data, 'test')

        if plot_path:
            assert Path(plot_path).exists()

    def test_coordinate_plot(self, sample_quality_data, tmp_path):
        """Test coordinate distribution plot"""
        reporter = QualityReporter(output_dir=str(tmp_path))
        plot_path = reporter._create_coordinate_plot(sample_quality_data, 'test')

        if plot_path:
            assert Path(plot_path).exists()

    def test_age_distribution_plot(self, sample_quality_data, tmp_path):
        """Test age distribution plot"""
        reporter = QualityReporter(output_dir=str(tmp_path))
        plot_path = reporter._create_age_distribution_plot(sample_quality_data, 'test')

        if plot_path:
            assert Path(plot_path).exists()

    def test_severity_plot(self, sample_quality_data, tmp_path):
        """Test severity distribution plot"""
        reporter = QualityReporter(output_dir=str(tmp_path))
        plot_path = reporter._create_severity_plot(sample_quality_data, 'test')

        if plot_path:
            assert Path(plot_path).exists()

    def test_missing_values_plot(self, sample_quality_data, tmp_path):
        """Test missing values heatmap"""
        reporter = QualityReporter(output_dir=str(tmp_path))
        plot_path = reporter._create_missing_values_plot(sample_quality_data, 'test')

        if plot_path:
            assert Path(plot_path).exists()


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
