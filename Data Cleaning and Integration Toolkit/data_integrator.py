"""
Data Integrator Module
Merges and integrates outbreak data from multiple sources
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Optional, Tuple
from pathlib import Path
from datetime import datetime
from fuzzywuzzy import fuzz, process


class DataIntegrator:
    """Integrates outbreak data from multiple sources"""

    def __init__(self):
        """Initialize the data integrator"""
        self.integration_log = []
        self.source_info = {}

    def load_multiple_sources(
        self,
        file_paths: List[str],
        source_names: Optional[List[str]] = None,
        file_types: Optional[List[str]] = None
    ) -> List[pd.DataFrame]:
        """
        Load data from multiple file sources

        Args:
            file_paths: List of file paths
            source_names: Optional list of source names for tracking
            file_types: Optional list of file types ('csv', 'json', 'excel')

        Returns:
            List of DataFrames
        """
        dataframes = []

        for i, file_path in enumerate(file_paths):
            source_name = source_names[i] if source_names else f"Source_{i+1}"

            # Detect file type if not provided
            if file_types and i < len(file_types):
                file_type = file_types[i]
            else:
                file_type = self._detect_file_type(file_path)

            # Load file
            df = self._load_file(file_path, file_type)

            if df is not None:
                # Add source tracking column
                df['_source'] = source_name

                # Store source info
                self.source_info[source_name] = {
                    'file_path': file_path,
                    'file_type': file_type,
                    'record_count': len(df),
                    'columns': df.columns.tolist()
                }

                dataframes.append(df)
                self._log(f"Loaded {len(df)} records from {source_name} ({file_type})")
            else:
                self._log(f"Failed to load {source_name} from {file_path}")

        return dataframes

    def _detect_file_type(self, file_path: str) -> str:
        """Detect file type from extension"""
        ext = Path(file_path).suffix.lower()

        if ext == '.csv':
            return 'csv'
        elif ext == '.json':
            return 'json'
        elif ext in ['.xlsx', '.xls']:
            return 'excel'
        else:
            return 'csv'  # Default

    def _load_file(self, file_path: str, file_type: str) -> Optional[pd.DataFrame]:
        """Load file based on type"""
        try:
            if file_type == 'csv':
                return pd.read_csv(file_path)
            elif file_type == 'json':
                return pd.read_json(file_path)
            elif file_type == 'excel':
                return pd.read_excel(file_path)
            else:
                return pd.read_csv(file_path)
        except Exception as e:
            self._log(f"Error loading file {file_path}: {str(e)}")
            return None

    def merge_datasets(
        self,
        dataframes: List[pd.DataFrame],
        merge_strategy: str = 'concat',
        merge_key: Optional[str] = None,
        conflict_resolution: str = 'first'
    ) -> pd.DataFrame:
        """
        Merge multiple datasets into one

        Args:
            dataframes: List of DataFrames to merge
            merge_strategy: 'concat' (stack rows) or 'join' (merge on key)
            merge_key: Column to use for joining (required if strategy='join')
            conflict_resolution: How to resolve conflicts ('first', 'last', 'mean', 'max')

        Returns:
            Merged DataFrame
        """
        if not dataframes:
            self._log("No dataframes to merge")
            return pd.DataFrame()

        if len(dataframes) == 1:
            self._log("Only one dataframe provided, returning as-is")
            return dataframes[0]

        self._log(f"Merging {len(dataframes)} datasets using strategy: {merge_strategy}")

        if merge_strategy == 'concat':
            # Simple concatenation (union of all rows)
            merged = self._concat_datasets(dataframes)

        elif merge_strategy == 'join' and merge_key:
            # Join on common key
            merged = self._join_datasets(dataframes, merge_key, conflict_resolution)

        else:
            self._log(f"Invalid merge strategy or missing merge key, using concat")
            merged = self._concat_datasets(dataframes)

        self._log(f"Merge complete: {len(merged)} total records")
        return merged

    def _concat_datasets(self, dataframes: List[pd.DataFrame]) -> pd.DataFrame:
        """Concatenate datasets (union of rows)"""
        # Find common columns
        all_columns = set()
        for df in dataframes:
            all_columns.update(df.columns)

        # Ensure all dataframes have all columns (fill with NaN if missing)
        aligned_dfs = []
        for df in dataframes:
            aligned_df = df.copy()
            for col in all_columns:
                if col not in aligned_df.columns:
                    aligned_df[col] = np.nan
            aligned_dfs.append(aligned_df)

        # Concatenate
        merged = pd.concat(aligned_dfs, ignore_index=True)

        return merged

    def _join_datasets(
        self,
        dataframes: List[pd.DataFrame],
        merge_key: str,
        conflict_resolution: str
    ) -> pd.DataFrame:
        """Join datasets on a common key"""
        # Start with first dataframe
        merged = dataframes[0].copy()

        # Progressively merge others
        for i, df in enumerate(dataframes[1:], start=1):
            source_name = df['_source'].iloc[0] if '_source' in df.columns else f"Source_{i+1}"

            if merge_key not in df.columns:
                self._log(f"Merge key '{merge_key}' not found in {source_name}, skipping")
                continue

            # Perform merge
            merged = self._merge_two_datasets(merged, df, merge_key, conflict_resolution)

        return merged

    def _merge_two_datasets(
        self,
        df1: pd.DataFrame,
        df2: pd.DataFrame,
        merge_key: str,
        conflict_resolution: str
    ) -> pd.DataFrame:
        """Merge two datasets on a key with conflict resolution"""
        # Find overlapping columns (excluding merge key and source)
        overlap_cols = set(df1.columns) & set(df2.columns)
        overlap_cols.discard(merge_key)
        overlap_cols.discard('_source')

        # Rename overlapping columns
        df1_renamed = df1.copy()
        df2_renamed = df2.copy()

        for col in overlap_cols:
            df1_renamed.rename(columns={col: f"{col}_x"}, inplace=True)
            df2_renamed.rename(columns={col: f"{col}_y"}, inplace=True)

        # Perform outer join to keep all records
        merged = pd.merge(df1_renamed, df2_renamed, on=merge_key, how='outer', suffixes=('_x', '_y'))

        # Resolve conflicts
        for col in overlap_cols:
            col_x = f"{col}_x"
            col_y = f"{col}_y"

            if col_x in merged.columns and col_y in merged.columns:
                if conflict_resolution == 'first':
                    merged[col] = merged[col_x].fillna(merged[col_y])
                elif conflict_resolution == 'last':
                    merged[col] = merged[col_y].fillna(merged[col_x])
                elif conflict_resolution == 'mean' and pd.api.types.is_numeric_dtype(merged[col_x]):
                    merged[col] = merged[[col_x, col_y]].mean(axis=1)
                elif conflict_resolution == 'max' and pd.api.types.is_numeric_dtype(merged[col_x]):
                    merged[col] = merged[[col_x, col_y]].max(axis=1)
                else:
                    merged[col] = merged[col_x].fillna(merged[col_y])

                # Drop the temporary columns
                merged.drop(columns=[col_x, col_y], inplace=True)

        return merged

    def fuzzy_match_records(
        self,
        df1: pd.DataFrame,
        df2: pd.DataFrame,
        match_column: str,
        threshold: int = 80
    ) -> pd.DataFrame:
        """
        Match records using fuzzy string matching

        Args:
            df1: First DataFrame
            df2: Second DataFrame
            match_column: Column to use for fuzzy matching
            threshold: Matching threshold (0-100)

        Returns:
            DataFrame with matched records
        """
        self._log(f"Performing fuzzy matching on '{match_column}' with threshold {threshold}")

        matches = []

        for idx1, row1 in df1.iterrows():
            val1 = str(row1[match_column])

            # Find best match in df2
            best_match = None
            best_score = 0

            for idx2, row2 in df2.iterrows():
                val2 = str(row2[match_column])
                score = fuzz.ratio(val1, val2)

                if score > best_score and score >= threshold:
                    best_score = score
                    best_match = (idx1, idx2, score)

            if best_match:
                matches.append(best_match)

        self._log(f"Found {len(matches)} fuzzy matches")

        # Create matched dataframe
        matched_records = []
        for idx1, idx2, score in matches:
            record = {}
            record['match_score'] = score

            # Add fields from df1
            for col in df1.columns:
                record[f"{col}_1"] = df1.loc[idx1, col]

            # Add fields from df2
            for col in df2.columns:
                record[f"{col}_2"] = df2.loc[idx2, col]

            matched_records.append(record)

        return pd.DataFrame(matched_records) if matched_records else pd.DataFrame()

    def standardize_schema(
        self,
        df: pd.DataFrame,
        schema_mapping: Dict[str, str]
    ) -> pd.DataFrame:
        """
        Standardize column names according to schema mapping

        Args:
            df: Input DataFrame
            schema_mapping: Dictionary mapping {current_name: standard_name}

        Returns:
            DataFrame with standardized column names
        """
        df_standardized = df.copy()

        # Rename columns according to mapping
        rename_dict = {}
        for current_name, standard_name in schema_mapping.items():
            if current_name in df_standardized.columns:
                rename_dict[current_name] = standard_name

        df_standardized.rename(columns=rename_dict, inplace=True)

        self._log(f"Standardized {len(rename_dict)} column names")

        return df_standardized

    def deduplicate_merged_data(
        self,
        df: pd.DataFrame,
        key_columns: Optional[List[str]] = None,
        keep: str = 'first'
    ) -> pd.DataFrame:
        """
        Remove duplicates from merged dataset

        Args:
            df: Input DataFrame
            key_columns: Columns to use for duplicate detection
            keep: 'first', 'last', or False to drop all duplicates

        Returns:
            Deduplicated DataFrame
        """
        original_count = len(df)

        if key_columns:
            # Only check specific columns
            df_dedup = df.drop_duplicates(subset=key_columns, keep=keep)
        else:
            # Check all columns
            df_dedup = df.drop_duplicates(keep=keep)

        removed = original_count - len(df_dedup)
        self._log(f"Removed {removed} duplicate records after merge")

        return df_dedup

    def add_integration_metadata(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add metadata about the integration process"""
        df['_integration_timestamp'] = datetime.now().isoformat()
        df['_integrated'] = True

        return df

    def get_integration_summary(self) -> Dict:
        """Get summary of integration process"""
        return {
            'timestamp': datetime.now().isoformat(),
            'sources': self.source_info,
            'total_sources': len(self.source_info),
            'integration_log': self.integration_log
        }

    def _log(self, message: str):
        """Add message to integration log"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] {message}"
        self.integration_log.append(log_entry)
        print(log_entry)

    def get_integration_log(self) -> List[str]:
        """Get the integration log"""
        return self.integration_log


if __name__ == "__main__":
    # Example usage
    print("Data Integrator Module")
    print("Use this module to merge and integrate data from multiple sources")
