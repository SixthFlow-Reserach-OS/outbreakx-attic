# Outbreak Data Standards

## Overview

This document defines the data standards for outbreak-related datasets used in the OutbreakX platform. Following these standards ensures data compatibility, quality, and interoperability.

## Standard Data Schema

### Required Fields

All outbreak datasets must include the following fields:

#### `patient_id` (string)
- **Description**: Unique identifier for each patient/case
- **Format**: Alphanumeric string
- **Pattern**: `^[A-Za-z0-9_-]+$`
- **Example**: `P00001`, `PATIENT_123`, `CASE-2024-001`
- **Notes**: Must be unique across the dataset

#### `timestamp` (string)
- **Description**: Date and time when the case was recorded
- **Format**: ISO 8601 datetime
- **Preferred**: `YYYY-MM-DD HH:MM:SS` or `YYYY-MM-DDTHH:MM:SS`
- **Example**: `2024-03-15 14:30:00`, `2024-03-15T14:30:00`
- **Notes**: Should include timezone information when possible

#### `latitude` (number)
- **Description**: Latitude coordinate of case location
- **Format**: Decimal degrees
- **Range**: -90 to 90
- **Precision**: Minimum 4 decimal places recommended
- **Example**: `6.9271`, `-33.8688`
- **Notes**: Use WGS84 coordinate system

#### `longitude` (number)
- **Description**: Longitude coordinate of case location
- **Format**: Decimal degrees
- **Range**: -180 to 180
- **Precision**: Minimum 4 decimal places recommended
- **Example**: `79.8612`, `151.2093`
- **Notes**: Use WGS84 coordinate system

### Optional Fields

The following fields are optional but recommended:

#### `age` (integer)
- **Description**: Patient age in years
- **Range**: 0 to 150
- **Example**: `25`, `67`
- **Notes**: Use 0 for infants less than 1 year old

#### `severity` (string)
- **Description**: Severity level of the case
- **Allowed Values**: `Mild`, `Moderate`, `Severe`, `Critical`
- **Example**: `Moderate`
- **Notes**: Use title case

#### `disease` (string)
- **Description**: Type of disease
- **Format**: Title case
- **Example**: `Dengue`, `COVID-19`, `Malaria`, `Cholera`
- **Notes**: Use standardized disease names

#### `status` (string)
- **Description**: Current patient status
- **Allowed Values**: `Active`, `Recovered`, `Deceased`, `Hospitalized`
- **Example**: `Active`
- **Notes**: Use title case

#### `location_name` (string)
- **Description**: Human-readable location name
- **Format**: Free text
- **Example**: `Colombo`, `Manhattan, New York`
- **Notes**: Should match coordinates when possible

#### `lab_confirmed` (boolean)
- **Description**: Whether case is laboratory confirmed
- **Format**: Boolean
- **Allowed Values**: `true`, `false`
- **Example**: `true`

#### `symptoms` (array of strings)
- **Description**: List of reported symptoms
- **Format**: Array of strings
- **Example**: `["fever", "headache", "rash"]`

## Data Quality Standards

### Completeness

- **Required fields**: Must have < 5% missing values
- **Optional fields**: Should have < 30% missing values
- **Coordinate data**: Must be present for geospatial analysis

### Accuracy

- **Coordinates**: Must be within valid ranges and correspond to actual locations
- **Dates**: Must be parseable and not in the future (except for projections)
- **Ages**: Must be realistic (0-150 years)
- **Severity levels**: Must use standardized categories

### Consistency

- **Date formats**: Use consistent format throughout dataset
- **Text casing**: Use consistent casing for categorical fields
- **Units**: Use consistent units (age in years, coordinates in decimal degrees)

### Uniqueness

- **Patient IDs**: Must be unique within dataset
- **Duplicate records**: Should be identified and resolved

### Timeliness

- **Data freshness**: Outbreak data should be < 24 hours old for real-time surveillance
- **Historical data**: Should include timestamp of data collection

## File Format Standards

### CSV Files

- **Encoding**: UTF-8
- **Line endings**: Unix-style (LF)
- **Delimiter**: Comma (,)
- **Quote character**: Double quotes (")
- **Header**: First row must contain column names
- **Missing values**: Represent as empty string or "NULL"

**Example:**
```csv
patient_id,timestamp,age,severity,latitude,longitude
P00001,2024-03-15 10:30:00,45,Moderate,6.9271,79.8612
P00002,2024-03-15 11:00:00,32,Mild,6.8563,79.8632
```

### JSON Files

- **Format**: Valid JSON
- **Structure**: Array of objects or object with data array
- **Date format**: ISO 8601 strings
- **Missing values**: Use `null`

**Example:**
```json
[
  {
    "patient_id": "P00001",
    "timestamp": "2024-03-15T10:30:00",
    "age": 45,
    "severity": "Moderate",
    "latitude": 6.9271,
    "longitude": 79.8612
  }
]
```

### GeoJSON Files

- **Format**: Valid GeoJSON FeatureCollection
- **Geometry**: Point geometry with [longitude, latitude]
- **Properties**: Include all outbreak data fields

**Example:**
```json
{
  "type": "FeatureCollection",
  "features": [
    {
      "type": "Feature",
      "geometry": {
        "type": "Point",
        "coordinates": [79.8612, 6.9271]
      },
      "properties": {
        "patient_id": "P00001",
        "timestamp": "2024-03-15T10:30:00",
        "age": 45,
        "severity": "Moderate"
      }
    }
  ]
}
```

## Coordinate System Standards

### Primary Coordinate System

- **System**: WGS84 (EPSG:4326)
- **Format**: Decimal degrees
- **Order**: Latitude, Longitude (except GeoJSON which uses Longitude, Latitude)

### Precision Guidelines

- **Street level**: 4-6 decimal places (±11m to ±0.11m)
- **Building level**: 6-8 decimal places (±0.11m to ±1.1mm)
- **Minimum**: 4 decimal places for outbreak tracking

### Validation

- Latitude: -90 ≤ lat ≤ 90
- Longitude: -180 ≤ lon ≤ 180
- Avoid (0, 0) - "Null Island" - usually indicates missing data

## Timestamp Standards

### Format Requirements

- **Preferred**: ISO 8601 format
- **Date-Time**: `YYYY-MM-DDTHH:MM:SS` or `YYYY-MM-DD HH:MM:SS`
- **Date only**: `YYYY-MM-DD`
- **Timezone**: Include timezone offset when possible (e.g., `+05:30`)

### Accepted Input Formats

The toolkit can parse multiple input formats:
- `YYYY-MM-DD HH:MM:SS`
- `DD/MM/YYYY HH:MM:SS`
- `MM/DD/YYYY HH:MM:SS`
- `YYYY-MM-DD`
- `DD/MM/YYYY`
- `MM/DD/YYYY`

### Output Format

- **Standard**: `YYYY-MM-DD HH:MM:SS` (24-hour format)
- **Timezone**: UTC or local timezone with offset

## Categorical Field Standards

### Severity Levels

Use these standardized severity categories:

| Level | Description | Criteria |
|-------|-------------|----------|
| Mild | Minimal symptoms | Outpatient treatment, no hospitalization |
| Moderate | Significant symptoms | May require hospitalization |
| Severe | Life-threatening | Requires hospitalization, ICU possible |
| Critical | Immediate life threat | ICU admission, life support needed |

### Disease Names

Use standardized disease names:
- Preferred: Official WHO names
- Format: Title case
- Examples: `Dengue`, `COVID-19`, `Malaria`, `Cholera`, `Ebola`

### Status Categories

| Status | Description |
|--------|-------------|
| Active | Currently infected/symptomatic |
| Recovered | No longer infected |
| Deceased | Died from disease |
| Hospitalized | Currently in hospital |

## Data Integration Standards

### When Merging Datasets

1. **Key matching**: Use `patient_id` as primary key
2. **Conflict resolution**:
   - Prefer laboratory-confirmed data over clinical diagnosis
   - Use most recent timestamp for conflicting values
   - Preserve source attribution

3. **Schema harmonization**:
   - Map source fields to standard schema
   - Document field mappings
   - Preserve original field names in metadata

### Multi-Source Integration

When integrating data from multiple sources:

1. **Source tracking**: Add `_source` field to track data origin
2. **Deduplication**: Remove duplicates after merging
3. **Quality scoring**: Prioritize higher-quality sources
4. **Metadata**: Maintain integration timestamp and provenance

## Privacy and Ethics Standards

### Data Anonymization

- **Remove**: Names, addresses, phone numbers, email
- **Generalize**: Exact coordinates to neighborhood level if needed
- **Pseudonymize**: Replace real IDs with generated IDs
- **Age**: Round to 5-year bins if detailed age is sensitive

### Data Sharing

- Ensure compliance with local data protection regulations
- Obtain necessary approvals before sharing
- Use secure transfer methods
- Document data usage permissions

## Validation Checklist

Before submitting data to OutbreakX, verify:

- [ ] All required fields present
- [ ] Patient IDs are unique
- [ ] Coordinates are valid and in correct range
- [ ] Timestamps are parseable
- [ ] Severity levels use standard categories
- [ ] No excessive missing values (< 5% for required fields)
- [ ] Data is in UTF-8 encoding
- [ ] Files are in accepted formats (CSV, JSON, GeoJSON)
- [ ] Privacy standards are met
- [ ] Documentation accompanies the dataset

## Resources

- **Schema file**: `config/schema.json`
- **Validation tool**: `python cli.py validate <file>`
- **Sample datasets**: `examples/sample_*.csv`
- **OutbreakX documentation**: https://github.com/SixthFlow-Reserach-OS/OutbreakX/

## Contact

For questions about data standards:
- Open an issue: https://github.com/SixthFlow-Reserach-OS/OutbreakX-attic/issues
- Refer to main project: https://github.com/SixthFlow-Reserach-OS/OutbreakX/
