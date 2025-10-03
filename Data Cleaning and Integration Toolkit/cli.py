#!/usr/bin/env python3
"""
Command-Line Interface for Data Cleaning and Integration Toolkit
Provides easy-to-use commands for cleaning and integrating outbreak data
"""

import click
import pandas as pd
from pathlib import Path
import yaml
from colorama import init, Fore, Style
from tqdm import tqdm

from data_validator import DataValidator
from data_cleaner import DataCleaner
from data_integrator import DataIntegrator
from data_transformer import DataTransformer
from quality_reporter import QualityReporter

# Initialize colorama for colored terminal output
init(autoreset=True)


def print_success(message):
    """Print success message in green"""
    click.echo(Fore.GREEN + "✓ " + message + Style.RESET_ALL)


def print_error(message):
    """Print error message in red"""
    click.echo(Fore.RED + "✗ " + message + Style.RESET_ALL)


def print_warning(message):
    """Print warning message in yellow"""
    click.echo(Fore.YELLOW + "⚠ " + message + Style.RESET_ALL)


def print_info(message):
    """Print info message in blue"""
    click.echo(Fore.BLUE + "ℹ " + message + Style.RESET_ALL)


@click.group()
@click.version_option(version='1.0.0', prog_name='Data Cleaning Toolkit')
def cli():
    """
    Data Cleaning and Integration Toolkit for OutbreakX

    A comprehensive toolkit for cleaning, validating, and integrating
    outbreak-related datasets for the OutbreakX platform.
    """
    pass


@cli.command()
@click.argument('input_file', type=click.Path(exists=True))
@click.option('--output', '-o', type=click.Path(), help='Output file path')
@click.option('--config', '-c', type=click.Path(exists=True), help='Configuration file')
@click.option('--report', '-r', is_flag=True, help='Generate quality report')
def clean(input_file, output, config, report):
    """
    Clean a single outbreak dataset

    Example:
        python cli.py clean data.csv --output clean_data.csv --report
    """
    print_info(f"Loading data from: {input_file}")

    try:
        # Load data
        df_original = pd.read_csv(input_file)
        print_success(f"Loaded {len(df_original)} records")

        # Initialize cleaner
        cleaner = DataCleaner(config_path=config)

        # Clean data
        print_info("Starting cleaning process...")
        df_clean = cleaner.clean_data(df_original)
        print_success(f"Cleaning complete: {len(df_clean)} records remaining")

        # Save cleaned data
        if output:
            output_path = Path(output)
        else:
            output_path = Path(input_file).with_stem(f"{Path(input_file).stem}_clean")

        df_clean.to_csv(output_path, index=False)
        print_success(f"Cleaned data saved to: {output_path}")

        # Generate report if requested
        if report:
            print_info("Generating quality report...")
            reporter = QualityReporter(output_dir=output_path.parent / 'reports')
            reporter.analyze_quality(df_clean, df_original)

            visualizations = reporter.generate_visualizations(df_clean, prefix='cleaning')
            reporter.generate_pdf_report(df_clean, visualizations, 'cleaning_report.pdf')
            reporter.save_metrics_json('cleaning_metrics.json')

            print_success("Quality report generated in reports/ directory")

    except Exception as e:
        print_error(f"Error during cleaning: {str(e)}")
        raise click.Abort()


@cli.command()
@click.argument('input_file', type=click.Path(exists=True))
@click.option('--schema', '-s', type=click.Path(exists=True), help='Schema file path')
@click.option('--output', '-o', type=click.Path(), help='Output report file')
def validate(input_file, schema, output):
    """
    Validate outbreak dataset against schema

    Example:
        python cli.py validate data.csv --schema config/schema.json
    """
    print_info(f"Validating data from: {input_file}")

    try:
        # Load data
        df = pd.read_csv(input_file)
        print_success(f"Loaded {len(df)} records")

        # Initialize validator
        validator = DataValidator(schema_path=schema)

        # Validate
        print_info("Running validation...")
        is_valid, report = validator.validate_dataframe(df)

        # Print summary
        validator.print_validation_summary(report)

        # Save report if output specified
        if output:
            validator.save_validation_report(report, output)
            print_success(f"Validation report saved to: {output}")

        # Exit with appropriate code
        if not is_valid:
            print_error("Validation failed!")
            raise click.Abort()
        else:
            print_success("Validation passed!")

    except Exception as e:
        print_error(f"Error during validation: {str(e)}")
        raise click.Abort()


@cli.command()
@click.argument('input_files', nargs=-1, type=click.Path(exists=True), required=True)
@click.option('--output', '-o', type=click.Path(), required=True, help='Output merged file')
@click.option('--strategy', '-s', type=click.Choice(['concat', 'join']), default='concat', help='Merge strategy')
@click.option('--key', '-k', help='Join key (required for join strategy)')
@click.option('--names', help='Comma-separated source names')
def integrate(input_files, output, strategy, key, names):
    """
    Integrate multiple outbreak datasets

    Example:
        python cli.py integrate file1.csv file2.csv -o merged.csv -s concat
    """
    print_info(f"Integrating {len(input_files)} datasets...")

    try:
        # Parse source names
        source_names = names.split(',') if names else None

        # Initialize integrator
        integrator = DataIntegrator()

        # Load datasets
        print_info("Loading datasets...")
        dataframes = integrator.load_multiple_sources(list(input_files), source_names)

        if not dataframes:
            print_error("No datasets loaded successfully")
            raise click.Abort()

        # Merge datasets
        print_info(f"Merging datasets using strategy: {strategy}")
        merged_df = integrator.merge_datasets(
            dataframes,
            merge_strategy=strategy,
            merge_key=key
        )

        # Deduplicate
        print_info("Removing duplicates...")
        merged_df = integrator.deduplicate_merged_data(merged_df)

        # Save merged data
        merged_df.to_csv(output, index=False)
        print_success(f"Integrated data saved to: {output} ({len(merged_df)} records)")

    except Exception as e:
        print_error(f"Error during integration: {str(e)}")
        raise click.Abort()


@cli.command()
@click.argument('input_file', type=click.Path(exists=True))
@click.option('--format', '-f', type=click.Choice(['csv', 'json', 'geojson', 'excel']), required=True, help='Output format')
@click.option('--output', '-o', type=click.Path(), required=True, help='Output file path')
def transform(input_file, format, output):
    """
    Transform outbreak dataset to different formats

    Example:
        python cli.py transform data.csv -f geojson -o output.geojson
    """
    print_info(f"Transforming {input_file} to {format}...")

    try:
        # Load data
        df = pd.read_csv(input_file)
        print_success(f"Loaded {len(df)} records")

        # Initialize transformer
        transformer = DataTransformer()

        # Transform to OutbreakX format first
        df_transformed = transformer.to_outbreakx_format(df)

        # Export to requested format
        if format == 'csv':
            transformer.to_csv(df_transformed, output)
        elif format == 'json':
            transformer.to_json(df_transformed, output)
        elif format == 'geojson':
            transformer.to_geojson(df_transformed, output)
        elif format == 'excel':
            transformer.to_excel(df_transformed, output)

        print_success(f"Transformation complete: {output}")

    except Exception as e:
        print_error(f"Error during transformation: {str(e)}")
        raise click.Abort()


@cli.command()
@click.argument('input_file', type=click.Path(exists=True))
@click.option('--output-dir', '-o', type=click.Path(), default='reports', help='Output directory for reports')
def report(input_file, output_dir):
    """
    Generate comprehensive quality report

    Example:
        python cli.py report data.csv --output-dir ./reports
    """
    print_info(f"Generating quality report for: {input_file}")

    try:
        # Load data
        df = pd.read_csv(input_file)
        print_success(f"Loaded {len(df)} records")

        # Initialize reporter
        reporter = QualityReporter(output_dir=output_dir)

        # Analyze quality
        print_info("Analyzing data quality...")
        reporter.analyze_quality(df)

        # Generate visualizations
        print_info("Generating visualizations...")
        visualizations = reporter.generate_visualizations(df)

        # Generate PDF report
        print_info("Creating PDF report...")
        reporter.generate_pdf_report(df, visualizations)

        # Save metrics
        reporter.save_metrics_json()

        print_success(f"Quality report generated in: {output_dir}")

    except Exception as e:
        print_error(f"Error generating report: {str(e)}")
        raise click.Abort()


@cli.command()
@click.argument('input_file', type=click.Path(exists=True))
@click.option('--config', '-c', type=click.Path(exists=True), help='Configuration file')
@click.option('--output', '-o', type=click.Path(), help='Output file path')
@click.option('--formats', '-f', multiple=True, type=click.Choice(['csv', 'json', 'geojson']), default=['csv', 'json', 'geojson'], help='Output formats')
def pipeline(input_file, config, output, formats):
    """
    Run complete cleaning pipeline (validate -> clean -> transform -> report)

    Example:
        python cli.py pipeline data.csv --config config.yaml --output clean_data.csv
    """
    print_info("="*60)
    print_info("RUNNING COMPLETE CLEANING PIPELINE")
    print_info("="*60)

    try:
        # 1. Load data
        print_info("\n[1/5] Loading data...")
        df_original = pd.read_csv(input_file)
        print_success(f"Loaded {len(df_original)} records")

        # 2. Validate
        print_info("\n[2/5] Validating data...")
        validator = DataValidator()
        is_valid, validation_report = validator.validate_dataframe(df_original)

        if not is_valid:
            print_warning(f"Validation found {len(validation_report['errors'])} errors")
        else:
            print_success("Validation passed")

        # 3. Clean
        print_info("\n[3/5] Cleaning data...")
        cleaner = DataCleaner(config_path=config)
        df_clean = cleaner.clean_data(df_original)
        print_success(f"Cleaned: {len(df_clean)} records remaining")

        # 4. Transform and export
        print_info("\n[4/5] Transforming and exporting...")
        transformer = DataTransformer()
        df_transformed = transformer.to_outbreakx_format(df_clean)

        # Set output path
        if output:
            base_path = Path(output)
        else:
            base_path = Path(input_file).with_stem(f"{Path(input_file).stem}_clean")

        # Export to requested formats
        for fmt in formats:
            output_file = base_path.with_suffix(f'.{fmt}' if fmt != 'geojson' else '.geojson')

            if fmt == 'csv':
                transformer.to_csv(df_transformed, str(output_file))
            elif fmt == 'json':
                transformer.to_json(df_transformed, str(output_file))
            elif fmt == 'geojson':
                transformer.to_geojson(df_transformed, str(output_file))

            print_success(f"Exported to: {output_file}")

        # 5. Generate quality report
        print_info("\n[5/5] Generating quality report...")
        reporter = QualityReporter(output_dir=base_path.parent / 'reports')
        reporter.analyze_quality(df_transformed, df_original)

        visualizations = reporter.generate_visualizations(df_transformed, prefix='pipeline')
        reporter.generate_pdf_report(df_transformed, visualizations, 'pipeline_report.pdf')
        reporter.save_metrics_json('pipeline_metrics.json')

        print_success("Quality report generated")

        print_info("\n" + "="*60)
        print_success("PIPELINE COMPLETE!")
        print_info("="*60)
        print_info(f"Original records: {len(df_original)}")
        print_info(f"Final records: {len(df_transformed)}")
        print_info(f"Removal rate: {((len(df_original) - len(df_transformed)) / len(df_original) * 100):.1f}%")

    except Exception as e:
        print_error(f"Pipeline failed: {str(e)}")
        raise click.Abort()


if __name__ == '__main__':
    cli()
