# Data Cleaning and Integration Toolkit

A comprehensive Python toolkit for cleaning, validating, and integrating outbreak-related datasets for the [OutbreakX](https://github.com/SixthFlow-Reserach-OS/OutbreakX/) platform.

## Overview

This toolkit streamlines the preprocessing of infectious disease outbreak data from multiple sources (health records, lab results, location data), ensuring high data quality for accurate analysis and model predictions. It addresses common data quality issues such as missing values, inconsistent formatting, duplicate records, and invalid geospatial coordinates.

## Features

- **Data Validation**: Schema validation, coordinate verification, timestamp parsing, range checks
- **Data Cleaning**: Missing value handling, duplicate removal, text standardization, outlier detection
- **Data Integration**: Multi-source merging, fuzzy matching, conflict resolution, schema standardization
- **Data Transformation**: Format conversion (CSV, JSON, GeoJSON, Excel), coordinate transformations, timezone handling
- **Quality Reporting**: Visual analytics, PDF reports, completeness metrics, before/after comparisons
- **Command-Line Interface**: Easy-to-use CLI for running cleaning pipelines

## Installation

### Requirements

- Python 3.7+
- pip package manager

### Setup

```bash
# Clone the repository
cd "Data Cleaning and Integration Toolkit"

# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Quick Start

### Using the Command-Line Interface

```bash
# Clean a single dataset
python cli.py clean data.csv --output clean_data.csv --report

# Validate data against schema
python cli.py validate data.csv --schema config/schema.json

# Integrate multiple datasets
python cli.py integrate file1.csv file2.csv --output merged.csv --strategy concat

# Transform to different format
python cli.py transform data.csv --format geojson --output data.geojson

# Generate quality report
python cli.py report data.csv --output-dir ./reports

# Run complete pipeline
python cli.py pipeline data.csv --config config/cleaning_config.yaml
```

### Using Python API

```python
from data_cleaner import DataCleaner
from data_validator import DataValidator
from data_transformer import DataTransformer
import pandas as pd

# Load data
df = pd.read_csv('outbreak_data.csv')

# Validate
validator = DataValidator()
is_valid, report = validator.validate_dataframe(df)
validator.print_validation_summary(report)

# Clean
cleaner = DataCleaner()
df_clean = cleaner.clean_data(df)

# Transform and export
transformer = DataTransformer()
df_transformed = transformer.to_outbreakx_format(df_clean)
transformer.to_geojson(df_transformed, 'output.geojson')
```

## Documentation

### Data Schema

The toolkit expects outbreak data with the following fields:

**Required Fields:**
- `patient_id`: Unique patient identifier (string)
- `timestamp`: Date and time (ISO 8601 format)
- `latitude`: Latitude coordinate (-90 to 90)
- `longitude`: Longitude coordinate (-180 to 180)

**Optional Fields:**
- `age`: Patient age (0-150)
- `severity`: Case severity (Mild, Moderate, Severe, Critical)
- `disease`: Disease type (e.g., Dengue, COVID-19, Malaria)
- `status`: Patient status (Active, Recovered, Deceased, Hospitalized)
- `location_name`: Human-readable location name
- `lab_confirmed`: Whether case is lab-confirmed (boolean)
- `symptoms`: Array of symptoms

See `config/schema.json` for the complete schema definition.

### Configuration

The toolkit uses YAML configuration files for customizing cleaning behavior. Example configuration in `config/cleaning_config.yaml`:

```yaml
# Missing value handling
missing_values:
  strategy: fill
  fields:
    age:
      strategy: fill
      fill_value: median
    severity:
      strategy: fill
      fill_value: mode

# Duplicate handling
duplicates:
  subset: ['patient_id', 'timestamp']
  keep: first

# Coordinate validation
validation:
  coordinate_bounds:
    enabled: true
    min_lat: -90
    max_lat: 90
    min_lon: -180
    max_lon: 180
```

### Modules

#### 1. `data_validator.py`
Validates data against schema and business rules.

**Key Features:**
- Schema validation (required fields, data types)
- Coordinate range validation
- Timestamp format validation
- Duplicate detection
- Missing value analysis

**Usage:**
```python
validator = DataValidator(schema_path='config/schema.json')
is_valid, report = validator.validate_dataframe(df)
validator.save_validation_report(report, 'validation_report.json')
```

#### 2. `data_cleaner.py`
Cleans and preprocesses outbreak data.

**Key Features:**
- Remove duplicates
- Handle missing values (drop, fill, interpolate)
- Standardize timestamps and text fields
- Clean geographic coordinates
- Standardize categorical values
- Outlier detection and handling

**Usage:**
```python
cleaner = DataCleaner(config_path='config/cleaning_config.yaml')
df_clean = cleaner.clean_data(df)
cleaner.save_cleaning_log('cleaning_log.txt')
```

#### 3. `data_integrator.py`
Merges data from multiple sources.

**Key Features:**
- Load from multiple file formats (CSV, JSON, Excel)
- Merge strategies (concatenate, join)
- Fuzzy matching for records
- Conflict resolution
- Schema standardization
- Deduplication

**Usage:**
```python
integrator = DataIntegrator()
dataframes = integrator.load_multiple_sources(['file1.csv', 'file2.csv'])
merged = integrator.merge_datasets(dataframes, merge_strategy='join', merge_key='patient_id')
```

#### 4. `data_transformer.py`
Transforms data to various formats.

**Key Features:**
- Export to CSV, JSON, GeoJSON, Excel
- OutbreakX format standardization
- Coordinate system transformations
- Timezone standardization
- Temporal/spatial aggregation
- Summary statistics generation

**Usage:**
```python
transformer = DataTransformer()
df_transformed = transformer.to_outbreakx_format(df)
transformer.to_geojson(df_transformed, 'output.geojson')
```

#### 5. `quality_reporter.py`
Generates data quality reports.

**Key Features:**
- Completeness analysis
- Data type distribution
- Uniqueness metrics
- Consistency checks
- Visual analytics (charts, plots)
- PDF report generation

**Usage:**
```python
reporter = QualityReporter(output_dir='reports')
reporter.analyze_quality(df_clean, df_original)
visualizations = reporter.generate_visualizations(df_clean)
reporter.generate_pdf_report(df_clean, visualizations)
```

## Examples

The `examples/` directory contains:

1. **generate_sample_data.py**: Generate messy sample datasets for testing
2. **usage_example.py**: Complete workflow examples

### Generate Sample Data

```bash
cd examples
python generate_sample_data.py
```

This creates three sample datasets with various data quality issues:
- `sample_health_records.csv`: Health records with missing values, inconsistent formatting
- `sample_lab_results.csv`: Lab test results
- `sample_location_data.csv`: Location supplementary data

### Run Examples

```bash
cd examples
python usage_example.py
```

## CLI Reference

### Commands

| Command | Description |
|---------|-------------|
| `clean` | Clean a single dataset |
| `validate` | Validate dataset against schema |
| `integrate` | Merge multiple datasets |
| `transform` | Transform to different formats |
| `report` | Generate quality report |
| `pipeline` | Run complete cleaning pipeline |

### CLI Options

#### `clean` command
```bash
python cli.py clean INPUT_FILE [OPTIONS]

Options:
  -o, --output PATH    Output file path
  -c, --config PATH    Configuration file
  -r, --report         Generate quality report
```

#### `validate` command
```bash
python cli.py validate INPUT_FILE [OPTIONS]

Options:
  -s, --schema PATH    Schema file path
  -o, --output PATH    Output report file
```

#### `integrate` command
```bash
python cli.py integrate FILE1 FILE2 ... [OPTIONS]

Options:
  -o, --output PATH          Output merged file (required)
  -s, --strategy [concat|join]  Merge strategy (default: concat)
  -k, --key TEXT             Join key (required for join strategy)
  --names TEXT               Comma-separated source names
```

#### `transform` command
```bash
python cli.py transform INPUT_FILE [OPTIONS]

Options:
  -f, --format [csv|json|geojson|excel]  Output format (required)
  -o, --output PATH                      Output file path (required)
```

#### `pipeline` command
```bash
python cli.py pipeline INPUT_FILE [OPTIONS]

Options:
  -c, --config PATH    Configuration file
  -o, --output PATH    Output file path
  -f, --formats        Output formats (multiple allowed)
```

## Testing

### Quick Test (Recommended)

```bash
# Generate sample data first
python examples/generate_sample_data.py

# Run all unit tests
python test_all.py
```

### Using pytest directly

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ -v --cov=. --cov-report=html
```

The toolkit includes 60+ unit tests covering all 5 core modules. See [TESTING_GUIDE.md](TESTING_GUIDE.md) for detailed testing instructions.

## Contributing

Contributions are welcome! This toolkit is part of the OutbreakX-Attic project.

### How to Contribute

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Make your changes
4. Add tests for new functionality
5. Commit your changes (`git commit -m 'Add AmazingFeature'`)
6. Push to the branch (`git push origin feature/AmazingFeature`)
7. Open a Pull Request

### Guidelines

- Follow PEP 8 style guidelines
- Write docstrings for all functions
- Add unit tests for new features
- Update documentation as needed
- Ensure all tests pass before submitting PR

## Project Structure

```
Data Cleaning and Integration Toolkit/
├── config/
│   ├── schema.json              # Data schema definition
│   └── cleaning_config.yaml     # Cleaning configuration
├── examples/
│   ├── generate_sample_data.py  # Generate test datasets
│   └── usage_example.py         # Usage examples
├── tests/
│   └── test_*.py                # Unit tests
├── docs/
│   └── data_standards.md        # Data standards documentation
├── data_validator.py            # Validation module
├── data_cleaner.py              # Cleaning module
├── data_integrator.py           # Integration module
├── data_transformer.py          # Transformation module
├── quality_reporter.py          # Reporting module
├── cli.py                       # Command-line interface
├── requirements.txt             # Python dependencies
└── README.md                    # This file
```

## Common Use Cases

### Use Case 1: Clean Single Dataset

```bash
# Validate first
python cli.py validate outbreak_data.csv --schema config/schema.json

# Clean with custom config
python cli.py clean outbreak_data.csv \
  --config config/cleaning_config.yaml \
  --output clean_data.csv \
  --report
```

### Use Case 2: Integrate Multiple Sources

```bash
# Merge health records and lab results
python cli.py integrate \
  health_records.csv \
  lab_results.csv \
  location_data.csv \
  --output integrated_data.csv \
  --strategy join \
  --key patient_id \
  --names "Health,Lab,Location"
```

### Use Case 3: Complete Pipeline

```bash
# Run full pipeline: validate -> clean -> transform -> report
python cli.py pipeline raw_data.csv \
  --config config/cleaning_config.yaml \
  --output final_data.csv \
  --formats csv json geojson
```

## Troubleshooting

### Common Issues

**Issue**: `ModuleNotFoundError: No module named 'geopandas'`
- **Solution**: Install missing dependencies: `pip install -r requirements.txt`

**Issue**: `ValueError: Missing required columns`
- **Solution**: Ensure your data has at minimum: patient_id, timestamp, latitude, longitude

**Issue**: Coordinates validation failing
- **Solution**: Check that coordinates are in decimal degrees format (not DMS) and within valid ranges

**Issue**: Date parsing errors
- **Solution**: Configure additional date formats in `config/cleaning_config.yaml`

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Acknowledgments

- Part of the [OutbreakX](https://github.com/SixthFlow-Reserach-OS/OutbreakX/) project
- Developed for Hacktoberfest 2024
- Contributing to infectious disease surveillance and public health

## Contact

For questions or issues:
- Open an issue in the [OutbreakX-Attic repository](https://github.com/SixthFlow-Reserach-OS/OutbreakX-attic/issues)
- Refer to the main [OutbreakX repository](https://github.com/SixthFlow-Reserach-OS/OutbreakX/)

## Related Tools

- **SEIR Model Simulation Toolkit**: Epidemic modeling tool in the same repository
- **OutbreakX Platform**: Main disease surveillance platform
