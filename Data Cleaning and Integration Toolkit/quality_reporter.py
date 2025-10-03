"""
Quality Reporter Module
Generates data quality reports and visualizations
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from typing import Dict, List, Optional
from pathlib import Path
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.units import inch
import json


class QualityReporter:
    """Generates comprehensive data quality reports"""

    def __init__(self, output_dir: str = 'reports'):
        """
        Initialize quality reporter

        Args:
            output_dir: Directory to save reports
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.metrics = {}

    def analyze_quality(self, df: pd.DataFrame, df_original: Optional[pd.DataFrame] = None) -> Dict:
        """
        Analyze data quality and generate metrics

        Args:
            df: Cleaned DataFrame
            df_original: Original DataFrame (for before/after comparison)

        Returns:
            Dictionary with quality metrics
        """
        print("Analyzing data quality...")

        self.metrics = {
            'timestamp': datetime.now().isoformat(),
            'total_records': len(df),
            'total_columns': len(df.columns),
            'completeness': self._analyze_completeness(df),
            'data_types': self._analyze_data_types(df),
            'uniqueness': self._analyze_uniqueness(df),
            'consistency': self._analyze_consistency(df),
            'validity': self._analyze_validity(df)
        }

        # Add before/after comparison if original provided
        if df_original is not None:
            self.metrics['comparison'] = self._compare_datasets(df_original, df)

        return self.metrics

    def _analyze_completeness(self, df: pd.DataFrame) -> Dict:
        """Analyze data completeness (missing values)"""
        completeness = {}

        for col in df.columns:
            total = len(df)
            missing = df[col].isna().sum()
            complete = total - missing
            completeness[col] = {
                'total': total,
                'complete': complete,
                'missing': missing,
                'completeness_pct': (complete / total * 100) if total > 0 else 0
            }

        overall_completeness = sum(c['completeness_pct'] for c in completeness.values()) / len(completeness) if completeness else 0

        return {
            'by_column': completeness,
            'overall_completeness': overall_completeness
        }

    def _analyze_data_types(self, df: pd.DataFrame) -> Dict:
        """Analyze data types distribution"""
        type_counts = df.dtypes.value_counts().to_dict()

        return {
            'type_distribution': {str(k): int(v) for k, v in type_counts.items()},
            'column_types': {col: str(dtype) for col, dtype in df.dtypes.items()}
        }

    def _analyze_uniqueness(self, df: pd.DataFrame) -> Dict:
        """Analyze data uniqueness"""
        uniqueness = {}

        for col in df.columns:
            total = len(df)
            unique = df[col].nunique()
            duplicates = total - unique

            uniqueness[col] = {
                'unique_values': unique,
                'duplicate_values': duplicates,
                'uniqueness_pct': (unique / total * 100) if total > 0 else 0
            }

        return uniqueness

    def _analyze_consistency(self, df: pd.DataFrame) -> Dict:
        """Analyze data consistency"""
        consistency = {}

        # Check timestamp consistency
        if 'timestamp' in df.columns:
            try:
                timestamps = pd.to_datetime(df['timestamp'])
                consistency['timestamp'] = {
                    'parseable': True,
                    'min_date': timestamps.min().isoformat(),
                    'max_date': timestamps.max().isoformat(),
                    'has_future_dates': (timestamps > datetime.now()).any(),
                    'has_old_dates': (timestamps < pd.Timestamp('1900-01-01')).any()
                }
            except:
                consistency['timestamp'] = {'parseable': False}

        # Check coordinate consistency
        if 'latitude' in df.columns and 'longitude' in df.columns:
            valid_coords = (
                (df['latitude'] >= -90) & (df['latitude'] <= 90) &
                (df['longitude'] >= -180) & (df['longitude'] <= 180)
            )
            consistency['coordinates'] = {
                'valid_count': int(valid_coords.sum()),
                'invalid_count': int((~valid_coords).sum()),
                'validity_pct': float(valid_coords.sum() / len(df) * 100) if len(df) > 0 else 0
            }

        return consistency

    def _analyze_validity(self, df: pd.DataFrame) -> Dict:
        """Analyze data validity"""
        validity = {}

        # Age validity
        if 'age' in df.columns:
            valid_age = (df['age'] >= 0) & (df['age'] <= 150)
            validity['age'] = {
                'valid_count': int(valid_age.sum()),
                'invalid_count': int((~valid_age).sum()),
                'validity_pct': float(valid_age.sum() / len(df) * 100) if len(df) > 0 else 0
            }

        # Severity validity
        if 'severity' in df.columns:
            standard_severities = ['Mild', 'Moderate', 'Severe', 'Critical']
            valid_severity = df['severity'].isin(standard_severities)
            validity['severity'] = {
                'valid_count': int(valid_severity.sum()),
                'invalid_count': int((~valid_severity).sum()),
                'unique_values': df['severity'].unique().tolist(),
                'validity_pct': float(valid_severity.sum() / len(df) * 100) if len(df) > 0 else 0
            }

        return validity

    def _compare_datasets(self, df_before: pd.DataFrame, df_after: pd.DataFrame) -> Dict:
        """Compare before and after datasets"""
        return {
            'records_before': len(df_before),
            'records_after': len(df_after),
            'records_removed': len(df_before) - len(df_after),
            'removal_pct': ((len(df_before) - len(df_after)) / len(df_before) * 100) if len(df_before) > 0 else 0,
            'columns_before': len(df_before.columns),
            'columns_after': len(df_after.columns)
        }

    def generate_visualizations(self, df: pd.DataFrame, prefix: str = 'quality') -> List[str]:
        """
        Generate quality visualizations

        Args:
            df: DataFrame to visualize
            prefix: Prefix for output files

        Returns:
            List of generated file paths
        """
        print("Generating visualizations...")
        sns.set_style("whitegrid")
        generated_files = []

        # 1. Missing values heatmap
        if df.isnull().any().any():
            fig_path = self._create_missing_values_plot(df, prefix)
            if fig_path:
                generated_files.append(fig_path)

        # 2. Data completeness bar chart
        fig_path = self._create_completeness_plot(df, prefix)
        if fig_path:
            generated_files.append(fig_path)

        # 3. Coordinate distribution map (if coordinates present)
        if 'latitude' in df.columns and 'longitude' in df.columns:
            fig_path = self._create_coordinate_plot(df, prefix)
            if fig_path:
                generated_files.append(fig_path)

        # 4. Temporal distribution (if timestamp present)
        if 'timestamp' in df.columns:
            fig_path = self._create_temporal_plot(df, prefix)
            if fig_path:
                generated_files.append(fig_path)

        # 5. Age distribution (if age present)
        if 'age' in df.columns:
            fig_path = self._create_age_distribution_plot(df, prefix)
            if fig_path:
                generated_files.append(fig_path)

        # 6. Severity distribution (if severity present)
        if 'severity' in df.columns:
            fig_path = self._create_severity_plot(df, prefix)
            if fig_path:
                generated_files.append(fig_path)

        return generated_files

    def _create_missing_values_plot(self, df: pd.DataFrame, prefix: str) -> Optional[str]:
        """Create missing values heatmap"""
        try:
            plt.figure(figsize=(12, 6))
            sns.heatmap(df.isnull(), cbar=True, cmap='viridis', yticklabels=False)
            plt.title('Missing Values Heatmap')
            plt.xlabel('Columns')
            plt.ylabel('Records')

            output_path = self.output_dir / f'{prefix}_missing_values.png'
            plt.savefig(output_path, bbox_inches='tight', dpi=100)
            plt.close()

            return str(output_path)
        except Exception as e:
            print(f"Error creating missing values plot: {e}")
            return None

    def _create_completeness_plot(self, df: pd.DataFrame, prefix: str) -> Optional[str]:
        """Create data completeness bar chart"""
        try:
            completeness_data = []
            for col in df.columns:
                completeness_pct = ((len(df) - df[col].isna().sum()) / len(df)) * 100
                completeness_data.append({'Column': col, 'Completeness %': completeness_pct})

            completeness_df = pd.DataFrame(completeness_data)

            plt.figure(figsize=(12, 6))
            plt.barh(completeness_df['Column'], completeness_df['Completeness %'])
            plt.xlabel('Completeness (%)')
            plt.title('Data Completeness by Column')
            plt.axvline(x=90, color='r', linestyle='--', label='90% threshold')
            plt.legend()
            plt.tight_layout()

            output_path = self.output_dir / f'{prefix}_completeness.png'
            plt.savefig(output_path, bbox_inches='tight', dpi=100)
            plt.close()

            return str(output_path)
        except Exception as e:
            print(f"Error creating completeness plot: {e}")
            return None

    def _create_coordinate_plot(self, df: pd.DataFrame, prefix: str) -> Optional[str]:
        """Create coordinate distribution scatter plot"""
        try:
            plt.figure(figsize=(10, 8))
            plt.scatter(df['longitude'], df['latitude'], alpha=0.5, s=10)
            plt.xlabel('Longitude')
            plt.ylabel('Latitude')
            plt.title('Geographic Distribution of Cases')
            plt.grid(True, alpha=0.3)

            output_path = self.output_dir / f'{prefix}_coordinates.png'
            plt.savefig(output_path, bbox_inches='tight', dpi=100)
            plt.close()

            return str(output_path)
        except Exception as e:
            print(f"Error creating coordinate plot: {e}")
            return None

    def _create_temporal_plot(self, df: pd.DataFrame, prefix: str) -> Optional[str]:
        """Create temporal distribution plot"""
        try:
            df_temp = df.copy()
            df_temp['timestamp'] = pd.to_datetime(df_temp['timestamp'], format='mixed', errors='coerce')
            df_temp['date'] = df_temp['timestamp'].dt.date

            daily_counts = df_temp.groupby('date').size()

            plt.figure(figsize=(12, 6))
            plt.plot(daily_counts.index, daily_counts.values, linewidth=2)
            plt.xlabel('Date')
            plt.ylabel('Number of Cases')
            plt.title('Temporal Distribution of Cases')
            plt.xticks(rotation=45)
            plt.grid(True, alpha=0.3)
            plt.tight_layout()

            output_path = self.output_dir / f'{prefix}_temporal.png'
            plt.savefig(output_path, bbox_inches='tight', dpi=100)
            plt.close()

            return str(output_path)
        except Exception as e:
            print(f"Error creating temporal plot: {e}")
            return None

    def _create_age_distribution_plot(self, df: pd.DataFrame, prefix: str) -> Optional[str]:
        """Create age distribution histogram"""
        try:
            plt.figure(figsize=(10, 6))
            plt.hist(df['age'].dropna(), bins=30, edgecolor='black')
            plt.xlabel('Age')
            plt.ylabel('Frequency')
            plt.title('Age Distribution')
            plt.grid(True, alpha=0.3)

            output_path = self.output_dir / f'{prefix}_age_distribution.png'
            plt.savefig(output_path, bbox_inches='tight', dpi=100)
            plt.close()

            return str(output_path)
        except Exception as e:
            print(f"Error creating age distribution plot: {e}")
            return None

    def _create_severity_plot(self, df: pd.DataFrame, prefix: str) -> Optional[str]:
        """Create severity distribution pie chart"""
        try:
            severity_counts = df['severity'].value_counts()

            plt.figure(figsize=(8, 8))
            plt.pie(severity_counts.values, labels=severity_counts.index, autopct='%1.1f%%', startangle=90)
            plt.title('Severity Distribution')

            output_path = self.output_dir / f'{prefix}_severity.png'
            plt.savefig(output_path, bbox_inches='tight', dpi=100)
            plt.close()

            return str(output_path)
        except Exception as e:
            print(f"Error creating severity plot: {e}")
            return None

    def generate_pdf_report(
        self,
        df: pd.DataFrame,
        visualization_paths: List[str],
        output_filename: str = 'quality_report.pdf'
    ):
        """
        Generate comprehensive PDF quality report

        Args:
            df: DataFrame being reported on
            visualization_paths: List of paths to visualization images
            output_filename: Output PDF filename
        """
        print("Generating PDF report...")

        output_path = self.output_dir / output_filename
        doc = SimpleDocTemplate(str(output_path), pagesize=letter)
        styles = getSampleStyleSheet()
        elements = []

        # Title
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            alignment=TA_CENTER,
            spaceAfter=30
        )
        elements.append(Paragraph("Data Quality Report", title_style))
        elements.append(Paragraph(
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            styles['Normal']
        ))
        elements.append(Spacer(1, 20))

        # Summary statistics
        elements.append(Paragraph("Summary Statistics", styles['Heading2']))
        summary_data = [
            ["Metric", "Value"],
            ["Total Records", f"{len(df):,}"],
            ["Total Columns", str(len(df.columns))],
            ["Overall Completeness", f"{self.metrics.get('completeness', {}).get('overall_completeness', 0):.1f}%"]
        ]
        summary_table = Table(summary_data, colWidths=[300, 200])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ]))
        elements.append(summary_table)
        elements.append(Spacer(1, 20))

        # Add visualizations
        elements.append(Paragraph("Data Quality Visualizations", styles['Heading2']))
        elements.append(Spacer(1, 10))

        for viz_path in visualization_paths:
            if Path(viz_path).exists():
                try:
                    elements.append(Image(viz_path, width=6*inch, height=4*inch))
                    elements.append(Spacer(1, 10))
                except Exception as e:
                    print(f"Error adding image {viz_path}: {e}")

        # Build PDF
        doc.build(elements)
        print(f"PDF report saved to: {output_path}")

    def save_metrics_json(self, output_filename: str = 'quality_metrics.json'):
        """Save quality metrics to JSON file"""
        output_path = self.output_dir / output_filename

        with open(output_path, 'w') as f:
            json.dump(self.metrics, f, indent=2, default=str)

        print(f"Quality metrics saved to: {output_path}")


if __name__ == "__main__":
    # Example usage
    print("Quality Reporter Module")
    print("Use this module to generate data quality reports and visualizations")
