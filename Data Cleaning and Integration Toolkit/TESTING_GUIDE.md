# Testing Guide

This guide will help you verify that all components of the Data Cleaning and Integration Toolkit are working properly.

## Step 1: Installation

```bash
cd "Data Cleaning and Integration Toolkit"

# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Step 2: Generate Sample Data

```bash
# Generate test datasets
cd examples
python generate_sample_data.py
cd ..
```

Expected output:
```
Generating sample messy datasets...
Sample datasets generated:
  - sample_health_records.csv (500 records)
  - sample_lab_results.csv (400 records)
  - sample_location_data.csv (300 records)
```

## Step 3: Test CLI Commands

### 3.1 Test Validation

```bash
python cli.py validate examples/sample_health_records.csv
```

Expected: Shows validation errors and warnings

### 3.2 Test Cleaning

```bash
python cli.py clean examples/sample_health_records.csv \
  --output examples/cleaned_data.csv \
  --config config/cleaning_config.yaml \
  --report
```

Expected: Creates cleaned_data.csv and generates reports/ directory with quality report

### 3.3 Test Integration

```bash
python cli.py integrate \
  examples/sample_health_records.csv \
  examples/sample_lab_results.csv \
  --output examples/merged_data.csv \
  --strategy join \
  --key patient_id
```

Expected: Creates merged_data.csv with integrated data

### 3.4 Test Transformation

```bash
python cli.py transform examples/cleaned_data.csv \
  --format geojson \
  --output examples/output.geojson
```

Expected: Creates output.geojson file

### 3.5 Test Full Pipeline

```bash
python cli.py pipeline examples/sample_health_records.csv \
  --config config/cleaning_config.yaml \
  --output examples/pipeline_output.csv
```

Expected: Complete pipeline with reports and multiple formats

## Step 4: Test Python API

```bash
# Run the usage examples
cd examples
python usage_example.py
cd ..
```

Expected: Both examples complete successfully with output files

## Step 5: Run Unit Tests

### Option 1: Quick Test (Recommended)

```bash
# Run all unit tests with simple test runner
python test_all.py
```

Expected: All tests pass with summary

### Option 2: Direct pytest

```bash
# Run all tests with pytest
pytest tests/ -v

# Run with coverage report
pytest tests/ -v --cov=. --cov-report=html
```

Expected: All tests pass

## Step 6: Verify Output Files

```bash
# Check that files were created
ls -lh examples/*.csv examples/*.json examples/*.geojson

# Check reports directory
ls -lh examples/reports/
```

## Quick Test Script

Save this as `run_all_tests.sh`:

```bash
#!/bin/bash
echo "================================"
echo "Testing Data Cleaning Toolkit"
echo "================================"

# Step 1: Generate sample data
echo -e "\n[1/6] Generating sample data..."
cd examples && python generate_sample_data.py && cd ..

# Step 2: Test validation
echo -e "\n[2/6] Testing validation..."
python cli.py validate examples/sample_health_records.csv

# Step 3: Test cleaning
echo -e "\n[3/6] Testing cleaning..."
python cli.py clean examples/sample_health_records.csv -o examples/test_clean.csv

# Step 4: Test integration
echo -e "\n[4/6] Testing integration..."
python cli.py integrate examples/sample_health_records.csv examples/sample_lab_results.csv -o examples/test_merged.csv --strategy concat

# Step 5: Test transformation
echo -e "\n[5/6] Testing transformation..."
python cli.py transform examples/test_clean.csv -f json -o examples/test_output.json

# Step 6: Run unit tests
echo -e "\n[6/6] Running unit tests..."
pytest tests/ -v

echo -e "\n================================"
echo "Testing Complete!"
echo "================================"
```

Make it executable and run:
```bash
chmod +x run_all_tests.sh
./run_all_tests.sh
```

## Common Issues and Solutions

### Issue: ModuleNotFoundError
**Solution**: Make sure you've activated the virtual environment and installed dependencies:
```bash
source venv/bin/activate
pip install -r requirements.txt
```

### Issue: "No such file or directory"
**Solution**: Make sure you're in the toolkit directory:
```bash
cd "Data Cleaning and Integration Toolkit"
```

### Issue: Permission denied for cli.py
**Solution**: Make it executable:
```bash
chmod +x cli.py
```

### Issue: Import errors in tests
**Solution**: Run tests from the toolkit root directory, not from tests/ directory

## Checklist

- [ ] Virtual environment created and activated
- [ ] Dependencies installed successfully
- [ ] Sample data generated (3 CSV files)
- [ ] Validation command works
- [ ] Cleaning command works and generates report
- [ ] Integration command works
- [ ] Transformation command works (all formats: csv, json, geojson)
- [ ] Pipeline command works
- [ ] Python examples run successfully
- [ ] Unit tests pass
- [ ] Output files are readable and contain expected data

## What to Look For

### Successful Run Indicators:
- ✓ Green checkmarks in output
- ✓ No Python tracebacks/errors
- ✓ Files created in examples/ directory
- ✓ Reports generated in examples/reports/
- ✓ Test suite shows "passed"

### Warning Signs:
- ✗ Red error messages
- ✗ Python tracebacks
- ✗ "FAILED" in test output
- ✗ Missing output files

If everything passes, the toolkit is working correctly! 🎉
