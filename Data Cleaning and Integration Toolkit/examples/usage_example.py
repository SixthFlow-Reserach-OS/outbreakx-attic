"""
Example usage of the Data Cleaning and Integration Toolkit
Demonstrates all major features
"""

import sys
from pathlib import Path

# Add parent directory to path to import modules
sys.path.insert(0, str(Path(__file__).parent.parent))

from data_validator import DataValidator
from data_cleaner import DataCleaner
from data_integrator import DataIntegrator
from data_transformer import DataTransformer
from quality_reporter import QualityReporter
import pandas as pd


def example_basic_cleaning():
    """Example: Basic data cleaning workflow"""
    print("\n" + "="*60)
    print("EXAMPLE: Basic Data Cleaning Workflow")
    print("="*60)

    # 1. Load data
    print("\n1. Loading sample data...")
    df = pd.read_csv('examples/sample_health_records.csv')
    print(f"   Loaded {len(df)} records")

    # 2. Validate data
    print("\n2. Validating data...")
    validator = DataValidator()
    is_valid, report = validator.validate_dataframe(df)
    print(f"   Validation: {'PASSED' if is_valid else 'FAILED'}")
    print(f"   Errors: {report['error_count']}, Warnings: {report['warning_count']}")

    # 3. Clean data
    print("\n3. Cleaning data...")
    cleaner = DataCleaner()
    df_clean = cleaner.clean_data(df)
    print(f"   Cleaned: {len(df_clean)} records remaining")
    print(f"   Removed: {len(df) - len(df_clean)} records")

    # 4. Transform to OutbreakX format
    print("\n4. Transforming to OutbreakX format...")
    transformer = DataTransformer()
    df_transformed = transformer.to_outbreakx_format(df_clean)

    # 5. Export to multiple formats
    print("\n5. Exporting to formats...")
    transformer.to_csv(df_transformed, 'examples/output_clean.csv')
    transformer.to_json(df_transformed, 'examples/output_clean.json')
    transformer.to_geojson(df_transformed, 'examples/output_clean.geojson')

    # 6. Generate quality report
    print("\n6. Generating quality report...")
    reporter = QualityReporter(output_dir='examples/reports')
    reporter.analyze_quality(df_transformed, df)
    visualizations = reporter.generate_visualizations(df_transformed)
    reporter.generate_pdf_report(df_transformed, visualizations)

    print("\n✓ Cleaning workflow complete!")


def example_data_integration():
    """Example: Integrating multiple data sources"""
    print("\n" + "="*60)
    print("EXAMPLE: Data Integration Workflow")
    print("="*60)

    # 1. Load multiple sources
    print("\n1. Loading multiple data sources...")
    integrator = DataIntegrator()

    file_paths = [
        'examples/sample_health_records.csv',
        'examples/sample_lab_results.csv'
    ]
    source_names = ['HealthRecords', 'LabResults']

    dataframes = integrator.load_multiple_sources(file_paths, source_names)

    # 2. Merge datasets
    print("\n2. Merging datasets...")
    merged_df = integrator.merge_datasets(
        dataframes,
        merge_strategy='join',
        merge_key='patient_id',
        conflict_resolution='first'
    )

    # 3. Deduplicate
    print("\n3. Removing duplicates...")
    merged_df = integrator.deduplicate_merged_data(merged_df, key_columns=['patient_id'])

    # 4. Save merged data
    print("\n4. Saving merged data...")
    merged_df.to_csv('examples/output_merged.csv', index=False)

    print("\n✓ Integration workflow complete!")


if __name__ == "__main__":
    print("\nData Cleaning and Integration Toolkit - Usage Examples")
    print("="*60)

    try:
        example_basic_cleaning()
        example_data_integration()

        print("\n" + "="*60)
        print("All examples completed successfully!")
        print("="*60)

    except FileNotFoundError as e:
        print(f"\nError: Sample data files not found.")
        print("Please run: python examples/generate_sample_data.py first")
    except Exception as e:
        print(f"\nError: {str(e)}")
        import traceback
        traceback.print_exc()
