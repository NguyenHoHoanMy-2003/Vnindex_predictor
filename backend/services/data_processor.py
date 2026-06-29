import pandas as pd
import numpy as np
from datetime import datetime
from typing import Tuple, Optional, List
import re


class DataProcessor:
    """Data processing utilities"""
    
    def __init__(self):
        self.date_formats = ["%d/%m/%Y", "%Y/%m/%d", "%d-%m-%Y", "%Y-%m-%d"]
    
    def parse_dates(self, df: pd.DataFrame) -> pd.DataFrame:
        """Parse dates with multiple formats"""
        # Find date column
        date_col = None
        for col in df.columns:
            if col.lower() in ["date", "ngày", "day"]:
                date_col = col
                break
        
        if date_col is None:
            for col in df.columns:
                if df[col].dtype == 'object' or df[col].dtype == 'datetime64[ns]':
                    sample = df[col].iloc[0] if len(df) > 0 else None
                    if sample and any(c.isdigit() for c in str(sample)):
                        date_col = col
                        break
        
        if date_col is None:
            raise ValueError("Could not find date column")
        
        def parse_single_date(val):
            if isinstance(val, (datetime, pd.Timestamp)):
                return val
            if pd.isna(val):
                return pd.NaT
            val = str(val).strip()
            if not val:
                return pd.NaT
            for fmt in self.date_formats:
                try:
                    return datetime.strptime(val, fmt)
                except ValueError:
                    continue
            try:
                return pd.to_datetime(val)
            except:
                return pd.NaT
        
        df['Date'] = df[date_col].apply(parse_single_date)
        df = df.dropna(subset=['Date'])
        df = df.set_index('Date')
        df = df.sort_index()
        
        return df
    
    def clean_numeric_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean numeric data - remove commas and convert to float"""
        df = df.copy()
        for col in df.columns:
            if col.lower() not in ['date', 'ngày', 'day']:
                if df[col].dtype == 'object':
                    # Remove commas, percent signs, and convert
                    df[col] = df[col].astype(str).str.replace(',', '')
                    df[col] = df[col].str.replace('%', '')
                    df[col] = df[col].str.replace('K', '')
                    df[col] = df[col].str.replace('M', '')
                    df[col] = pd.to_numeric(df[col], errors='coerce')
        return df
    
    def prepare_data_for_forecast(self, df: pd.DataFrame, target_col: str = "Close") -> Tuple[np.ndarray, np.ndarray]:
        """Prepare X (features) and y (target) for forecasting"""
        df = self.clean_numeric_data(df)
        
        # Use all numeric columns as features
        feature_cols = [col for col in df.columns if col != target_col and pd.api.types.is_numeric_dtype(df[col])]
        
        if len(feature_cols) == 0:
            # If no numeric columns, use all columns except target
            feature_cols = [col for col in df.columns if col != target_col]
            df[feature_cols] = df[feature_cols].apply(pd.to_numeric, errors='coerce')
        
        X = df[feature_cols].values
        y = df[target_col].values
        
        return X, y
    
    def prepare_lstm_data(self, X: np.ndarray, y: np.ndarray, lookback: int = 45) -> Tuple[np.ndarray, np.ndarray]:
        """Prepare data for LSTM with lookback windows"""
        X_lstm, y_lstm = [], []
        for i in range(lookback, len(X)):
            X_lstm.append(X[i-lookback:i])
            y_lstm.append(y[i])
        return np.array(X_lstm), np.array(y_lstm)