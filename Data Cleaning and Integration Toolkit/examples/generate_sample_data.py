"""
Generate sample messy outbreak data for testing the cleaning toolkit
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random


def generate_messy_health_records(n_records=500):
    """Generate messy health records with various data quality issues"""
    np.random.seed(42)
    random.seed(42)

    data = []
    start_date = datetime(2024, 1, 1)

    for i in range(n_records):
        # Introduce various data quality issues

        # Patient ID - some missing, some duplicates
        if random.random() < 0.02:  # 2% missing
            patient_id = None
        elif random.random() < 0.05:  # 5% duplicates
            patient_id = f"P{random.randint(1, 100):05d}"
        else:
            patient_id = f"P{i+1:05d}"

        # Timestamp - various formats, some missing, some invalid
        days_offset = random.randint(0, 90)
        timestamp = start_date + timedelta(days=days_offset, hours=random.randint(0, 23))

        if random.random() < 0.03:  # 3% missing
            timestamp = None
        else:
            # Use different date formats
            format_choice = random.choice([
                timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                timestamp.strftime("%d/%m/%Y %H:%M"),
                timestamp.strftime("%m/%d/%Y"),
                timestamp.strftime("%Y-%m-%d")
            ])
            timestamp = format_choice

        # Age - some missing, some invalid
        if random.random() < 0.05:  # 5% missing
            age = None
        elif random.random() < 0.02:  # 2% invalid
            age = random.choice([-5, 200, 999])
        else:
            age = int(np.random.normal(45, 20))

        # Severity - inconsistent naming, some missing
        if random.random() < 0.04:  # 4% missing
            severity = None
        else:
            severity = random.choice([
                'Mild', 'mild', 'MILD', 'low', 'minor',
                'Moderate', 'moderate', 'medium',
                'Severe', 'severe', 'SEVERE', 'high',
                'Critical', 'critical', 'very severe'
            ])

        # Coordinates - some missing, some invalid, some at (0,0)
        # Centered on Colombo, Sri Lanka (6.9271, 79.8612)
        if random.random() < 0.05:  # 5% missing
            latitude = None
            longitude = None
        elif random.random() < 0.01:  # 1% at null island
            latitude = 0.0
            longitude = 0.0
        elif random.random() < 0.02:  # 2% invalid
            latitude = random.choice([100, -100, 999])
            longitude = random.choice([200, -200, 999])
        else:
            # Valid coordinates around Colombo
            latitude = 6.9271 + np.random.normal(0, 0.03)
            longitude = 79.8612 + np.random.normal(0, 0.03)

        # Location name - some missing, inconsistent formatting
        if random.random() < 0.10:  # 10% missing
            location_name = None
        else:
            location_name = random.choice([
                'Colombo', 'colombo', 'COLOMBO', '  Colombo  ',
                'Dehiwala', 'Mount Lavinia', 'Moratuwa',
                'Nugegoda', 'Maharagama', 'Kotte'
            ])

        data.append({
            'patient_id': patient_id,
            'timestamp': timestamp,
            'age': age,
            'severity': severity,
            'latitude': latitude,
            'longitude': longitude,
            'location_name': location_name
        })

    df = pd.DataFrame(data)
    return df


def generate_messy_lab_results(n_records=400):
    """Generate messy lab results data"""
    np.random.seed(43)
    random.seed(43)

    data = []

    for i in range(n_records):
        # Some patient IDs match health records, some don't
        if random.random() < 0.7:  # 70% match health records
            patient_id = f"P{random.randint(1, 500):05d}"
        else:
            patient_id = f"L{i+1:05d}"

        # Disease - inconsistent naming
        disease = random.choice([
            'Dengue', 'dengue', 'DENGUE', 'Dengue Fever',
            'COVID-19', 'Covid-19', 'covid',
            'Malaria', 'malaria'
        ])

        # Lab confirmed - various formats
        lab_confirmed = random.choice([
            True, False, 'Yes', 'No', 'yes', 'no', 'Y', 'N', 1, 0, None
        ])

        # Test date
        test_date = datetime(2024, 1, 1) + timedelta(days=random.randint(0, 90))
        if random.random() < 0.03:
            test_date = None

        data.append({
            'patient_id': patient_id,
            'disease': disease,
            'lab_confirmed': lab_confirmed,
            'test_date': test_date
        })

    df = pd.DataFrame(data)
    return df


def generate_messy_location_data(n_records=300):
    """Generate messy location supplementary data"""
    np.random.seed(44)
    random.seed(44)

    data = []

    locations = [
        ('Colombo', 6.9271, 79.8612),
        ('Dehiwala', 6.8563, 79.8632),
        ('Mount Lavinia', 6.8386, 79.8628),
        ('Moratuwa', 6.7730, 79.8816),
        ('Nugegoda', 6.8649, 79.8997)
    ]

    for i in range(n_records):
        location = random.choice(locations)

        # Add some coordinate variation and errors
        if random.random() < 0.90:
            lat = location[1] + np.random.normal(0, 0.01)
            lon = location[2] + np.random.normal(0, 0.01)
        else:
            lat = None
            lon = None

        # Population density (optional field)
        population_density = random.randint(1000, 10000) if random.random() > 0.2 else None

        data.append({
            'location_name': location[0],
            'latitude': lat,
            'longitude': lon,
            'population_density': population_density,
            'district': 'Colombo'
        })

    df = pd.DataFrame(data)
    return df


if __name__ == "__main__":
    print("Generating sample messy datasets...")

    # Generate datasets
    health_records = generate_messy_health_records()
    lab_results = generate_messy_lab_results()
    location_data = generate_messy_location_data()

    # Save to CSV
    health_records.to_csv('examples/sample_health_records.csv', index=False)
    lab_results.to_csv('examples/sample_lab_results.csv', index=False)
    location_data.to_csv('examples/sample_location_data.csv', index=False)

    print("Sample datasets generated:")
    print(f"  - sample_health_records.csv ({len(health_records)} records)")
    print(f"  - sample_lab_results.csv ({len(lab_results)} records)")
    print(f"  - sample_location_data.csv ({len(location_data)} records)")
    print("\nThese datasets contain various data quality issues including:")
    print("  - Missing values")
    print("  - Inconsistent formatting")
    print("  - Invalid coordinates")
    print("  - Duplicate records")
    print("  - Inconsistent categorical values")
