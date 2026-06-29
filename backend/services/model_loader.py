# model_loader.py
import pickle
import joblib
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Optional, Any, Tuple, List, Dict
import os
import warnings
from datetime import datetime

warnings.filterwarnings("ignore")

# Suppress TensorFlow warnings
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'
os.environ['TF_ENABLE_ONEDNN_OPTS'] = '0'

import tensorflow as tf
from tensorflow import keras


class ModelLoader:
    """Load and manage pre-trained models"""
    
    def __init__(self, model_dir: Optional[Path] = None, data_dir: Optional[Path] = None):
        if model_dir is None:
            model_dir = Path(__file__).parent.parent / "models"
        self.model_dir = model_dir
        self.model_dir.mkdir(parents=True, exist_ok=True)
        
        if data_dir is None:
            data_dir = Path(__file__).parent.parent / "data"
        self.data_dir = data_dir
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        # Models
        self.ardl_model = None
        self.ardl_scaler = None
        self.ardl_loaded = False
        self.ardl_p = 5
        self.ardl_q = 2
        
        self.lstm_model = None
        self.lstm_x_scaler = None  # Scaler cho PCA features (11 components)
        self.lstm_y_scaler = None  # Scaler cho target (VNINDEX)
        self.lstm_lookback = 45
        self.lstm_loaded = False
        
        self.pca_model = None
        self.pca_loaded = False
        self.pca_features = None
        
        self.scaler_params = None
        self.scaler_loaded = False
        
        # PCA Data - Load từ 3 file CSV
        self.train_pca_df = None
        self.val_pca_df = None
        self.test_pca_df = None
        self.combined_pca_df = None
        
        # VNINDEX data
        self.vnindex_close = None
        self.vnindex_data = None
        self.cleaned_data = None
        
        # Test set info
        self.test_start_date = None
        self.test_end_date = None
        self.test_dates = None
        
        self._load_models()
        self._load_scaler()
        self._load_pca_data()
        self._load_vnindex_data()
        self._combine_pca_data()
        self._determine_test_range()
        
        # Cập nhật pca_features từ combined_pca_df
        if self.combined_pca_df is not None:
            self.pca_features = self.combined_pca_df
            if self.vnindex_data is not None:
                self.cleaned_data = self.vnindex_data
            else:
                self.cleaned_data = self.combined_pca_df
    
    def _load_models(self):
        """Load all available models"""
        # Load PCA
        pca_path = self.model_dir / "pca_model.pkl"
        if pca_path.exists():
            try:
                with open(pca_path, "rb") as f:
                    self.pca_model = pickle.load(f)
                    self.pca_loaded = True
                print(f"[MODEL LOADER] PCA model loaded: {self.pca_model.n_components_} components")
            except Exception as e:
                print(f"[MODEL LOADER] Failed to load PCA: {e}")
        else:
            print(f"[MODEL LOADER] PCA model not found at {pca_path}")
        
        # Load ARDL - P5_Q2
        ardl_path = self.model_dir / "ardl_model_P5_Q2.pkl"
        if ardl_path.exists():
            try:
                with open(ardl_path, "rb") as f:
                    bundle = pickle.load(f)
                    self.ardl_model = bundle.get("results")
                    self.ardl_scaler = bundle.get("scaler")
                    self.ardl_loaded = True
                    self.ardl_p = 5
                    self.ardl_q = 2
                print(f"[MODEL LOADER] ARDL model loaded from {ardl_path.name} (P={self.ardl_p}, Q={self.ardl_q})")
            except Exception as e:
                print(f"[MODEL LOADER] Failed to load ARDL: {e}")
        else:
            print(f"[MODEL LOADER] ARDL model not found at {ardl_path}")
        
        # Load LSTM - lb45_bs16
        lstm_path = self.model_dir / "lstm_vnindex_lb45_bs16.pkl"
        if lstm_path.exists():
            try:
                with open(lstm_path, "rb") as f:
                    bundle = pickle.load(f)
                    if "model_config_json" in bundle:
                        self.lstm_model = keras.models.model_from_json(bundle["model_config_json"])
                        self.lstm_model.set_weights(bundle["model_weights"])
                    
                    # Lấy scalers từ bundle
                    self.lstm_x_scaler = bundle.get("x_scaler")
                    self.lstm_y_scaler = bundle.get("y_scaler")
                    self.lstm_lookback = bundle.get("lookback", 45)
                    self.lstm_loaded = True
                    
                    print(f"[MODEL LOADER] LSTM model loaded (lookback={self.lstm_lookback})")
                    print(f"[MODEL LOADER] LSTM x_scaler: {self.lstm_x_scaler is not None}")
                    print(f"[MODEL LOADER] LSTM y_scaler: {self.lstm_y_scaler is not None}")
                    
                    # Nếu không có x_scaler trong bundle, tạo từ dữ liệu train_pca
                    if self.lstm_x_scaler is None and self.train_pca_df is not None:
                        from sklearn.preprocessing import StandardScaler
                        self.lstm_x_scaler = StandardScaler()
                        # Lấy các cột PC
                        pc_cols = [c for c in self.train_pca_df.columns if c.startswith('PC')]
                        X_train = self.train_pca_df[pc_cols].values
                        self.lstm_x_scaler.fit(X_train)
                        print(f"[MODEL LOADER] Created x_scaler from train_pca (shape: {X_train.shape})")
                        
                    # Nếu không có y_scaler, tạo từ dữ liệu train_pca
                    if self.lstm_y_scaler is None and self.train_pca_df is not None:
                        from sklearn.preprocessing import StandardScaler
                        self.lstm_y_scaler = StandardScaler()
                        # Lấy target
                        if 'VNINDEX' in self.train_pca_df.columns:
                            y_train = self.train_pca_df['VNINDEX'].values.reshape(-1, 1)
                        else:
                            # Fallback: dùng PC1
                            y_train = self.train_pca_df['PC1'].values.reshape(-1, 1)
                        self.lstm_y_scaler.fit(y_train)
                        print(f"[MODEL LOADER] Created y_scaler from train_pca")
            except Exception as e:
                print(f"[MODEL LOADER] Failed to load LSTM: {e}")
        else:
            print(f"[MODEL LOADER] LSTM model not found at {lstm_path}")
    
    def _load_scaler(self):
        """Load Z-score scaler params"""
        scaler_path = self.model_dir / "scaler_params.pkl"
        if scaler_path.exists():
            try:
                with open(scaler_path, "rb") as f:
                    self.scaler_params = pickle.load(f)
                    self.scaler_loaded = True
                print("[MODEL LOADER] Scaler params loaded")
            except Exception as e:
                print(f"[MODEL LOADER] Failed to load scaler: {e}")
        else:
            print(f"[MODEL LOADER] scaler_params.pkl not found")
    
    def _load_pca_data(self):
        """Load PCA data từ 3 file CSV"""
        train_path = self.data_dir / "train_pca.csv"
        if train_path.exists():
            try:
                self.train_pca_df = pd.read_csv(train_path, index_col=0, parse_dates=True)
                print(f"[MODEL LOADER] Loaded train_pca.csv: {self.train_pca_df.shape}")
            except Exception as e:
                print(f"[MODEL LOADER] Failed to load train_pca.csv: {e}")
        else:
            print(f"[MODEL LOADER] ERROR: train_pca.csv not found at {train_path}")
            return
        
        val_path = self.data_dir / "val_pca.csv"
        if val_path.exists():
            try:
                self.val_pca_df = pd.read_csv(val_path, index_col=0, parse_dates=True)
                print(f"[MODEL LOADER] Loaded val_pca.csv: {self.val_pca_df.shape}")
            except Exception as e:
                print(f"[MODEL LOADER] Failed to load val_pca.csv: {e}")
        else:
            print(f"[MODEL LOADER] WARNING: val_pca.csv not found at {val_path}")
        
        test_path = self.data_dir / "test_pca.csv"
        if test_path.exists():
            try:
                self.test_pca_df = pd.read_csv(test_path, index_col=0, parse_dates=True)
                print(f"[MODEL LOADER] Loaded test_pca.csv: {self.test_pca_df.shape}")
                self.test_dates = self.test_pca_df.index
                self.test_start_date = self.test_pca_df.index.min()
                self.test_end_date = self.test_pca_df.index.max()
                print(f"[MODEL LOADER] Test range: {self.test_start_date} to {self.test_end_date}")
            except Exception as e:
                print(f"[MODEL LOADER] Failed to load test_pca.csv: {e}")
        else:
            print(f"[MODEL LOADER] ERROR: test_pca.csv not found at {test_path}")
            return
    
    def _load_vnindex_data(self):
        """Load VNINDEX data để align target"""
        # Ưu tiên: load từ vnindex_target.csv
        vnindex_target_path = self.data_dir / "vnindex_target.csv"
        if vnindex_target_path.exists():
            try:
                # Đọc với định dạng: Ngày, VNINDEX
                self.vnindex_data = pd.read_csv(vnindex_target_path, parse_dates=['Ngày'])
                self.vnindex_data = self.vnindex_data.set_index('Ngày')
                
                if 'VNINDEX' in self.vnindex_data.columns:
                    self.vnindex_close = self.vnindex_data['VNINDEX'].dropna()
                    print(f"[MODEL LOADER] VNINDEX Close loaded from vnindex_target.csv: {self.vnindex_close.shape}")
                    print(f"[MODEL LOADER] Date range: {self.vnindex_close.index.min()} -> {self.vnindex_close.index.max()}")
                    return
                else:
                    print(f"[MODEL LOADER] vnindex_target.csv missing 'VNINDEX' column")
            except Exception as e:
                print(f"[MODEL LOADER] Failed to load vnindex_target.csv: {e}")
        
        # Fallback 1: load từ VNIndex.csv (định dạng Date;Close;...)
        vnindex_path = self.data_dir / "VNIndex.csv"
        if vnindex_path.exists():
            try:
                # Thử đọc với dấu phân cách ;
                for sep in [';', ',']:
                    try:
                        self.vnindex_data = pd.read_csv(
                            vnindex_path, 
                            sep=sep, 
                            parse_dates=['Date'],
                            dayfirst=True  # Ngày ở định dạng DD/MM/YYYY
                        )
                        print(f"[MODEL LOADER] Read VNIndex.csv with separator: '{sep}'")
                        break
                    except:
                        continue
                
                if self.vnindex_data is None:
                    # Fallback: để pandas tự detect
                    self.vnindex_data = pd.read_csv(vnindex_path, parse_dates=['Date'], dayfirst=True)
                
                self.vnindex_data = self.vnindex_data.set_index('Date')
                
                # Tìm cột Close (có thể là 'Close' hoặc 'close')
                close_col = None
                for col in self.vnindex_data.columns:
                    if col.lower() == 'close':
                        close_col = col
                        break
                
                if close_col is None:
                    print(f"[MODEL LOADER] WARNING: No 'Close' column found in VNIndex.csv")
                    print(f"[MODEL LOADER] Columns found: {self.vnindex_data.columns.tolist()}")
                    return
                
                # Clean dữ liệu số
                self.vnindex_data[close_col] = self.vnindex_data[close_col].astype(str)
                self.vnindex_data[close_col] = self.vnindex_data[close_col].str.replace(',', '')
                self.vnindex_data[close_col] = self.vnindex_data[close_col].str.replace('%', '')
                self.vnindex_data[close_col] = pd.to_numeric(self.vnindex_data[close_col], errors='coerce')
                
                self.vnindex_close = self.vnindex_data[close_col].dropna()
                print(f"[MODEL LOADER] VNINDEX Close loaded from VNIndex.csv: {self.vnindex_close.shape}")
                print(f"[MODEL LOADER] Date range: {self.vnindex_close.index.min()} -> {self.vnindex_close.index.max()}")
                return
                
            except Exception as e:
                print(f"[MODEL LOADER] Failed to load VNIndex.csv: {e}")
                import traceback
                traceback.print_exc()
        else:
            print(f"[MODEL LOADER] VNIndex.csv not found at {vnindex_path}")
        
        # Fallback 2: tạo từ cleaned_data nếu có
        if self.cleaned_data is not None and 'VNINDEX' in self.cleaned_data.columns:
            self.vnindex_close = self.cleaned_data['VNINDEX'].dropna()
            print(f"[MODEL LOADER] VNINDEX Close loaded from cleaned_data: {self.vnindex_close.shape}")
            return
        
        print("[MODEL LOADER] ERROR: Could not load VNINDEX data!")
    
    def _combine_pca_data(self):
        """Gộp train, val, test PCA data thành 1 DataFrame"""
        dfs = []
        
        if self.train_pca_df is not None:
            dfs.append(self.train_pca_df)
        if self.val_pca_df is not None:
            dfs.append(self.val_pca_df)
        if self.test_pca_df is not None:
            dfs.append(self.test_pca_df)
        
        if dfs:
            self.combined_pca_df = pd.concat(dfs)
            self.combined_pca_df = self.combined_pca_df.sort_index()
            print(f"[MODEL LOADER] Combined PCA data: {self.combined_pca_df.shape}")
            self.pca_features = self.combined_pca_df
        else:
            print("[MODEL LOADER] ERROR: No PCA data available!")
    
    def _determine_test_range(self):
        """Xác định test range từ test_pca.csv"""
        if self.test_start_date is not None:
            return
        self.test_start_date = pd.Timestamp("2024-10-28")
        self.test_end_date = pd.Timestamp("2025-04-29")
        print(f"[MODEL LOADER] Test range (default): {self.test_start_date} to {self.test_end_date}")
    
    def get_pca_features_for_forecast(self) -> Tuple[np.ndarray, np.ndarray, pd.Index]:
        """Get ALL PCA features cho dự báo"""
        if self.combined_pca_df is None:
            print("[MODEL LOADER] No PCA features available")
            return None, None, None
        
        df = self.combined_pca_df.copy()
        
        # Target là VNINDEX Close (align theo dates)
        if self.vnindex_close is not None:
            df.index = pd.to_datetime(df.index)
            vnindex_index = pd.to_datetime(self.vnindex_close.index)
            
            common_dates = df.index.intersection(vnindex_index)
            if len(common_dates) > 0:
                df = df.loc[common_dates]
                df['VNINDEX'] = self.vnindex_close.loc[common_dates]
                print(f"[MODEL LOADER] Using VNINDEX Close as target ({len(common_dates)} aligned dates)")
            else:
                df['VNINDEX'] = df['PC1']
                print("[MODEL LOADER] WARNING: No aligned dates, using PC1 as target")
        else:
            df['VNINDEX'] = df['PC1']
            print("[MODEL LOADER] Using PC1 as target")
        
        feature_cols = [c for c in df.columns if c != 'VNINDEX']
        X = df[feature_cols].values
        y = df['VNINDEX'].values
        
        print(f"[MODEL LOADER] PCA features shape: {X.shape}, target length: {len(y)}")
        print(f"[MODEL LOADER] Date range: {df.index.min()} -> {df.index.max()}")
        
        return X, y, df.index
    
    def get_test_date_range(self) -> Tuple[Optional[pd.Timestamp], Optional[pd.Timestamp]]:
        return self.test_start_date, self.test_end_date
    
    def get_actual_value(self, forecast_date: datetime) -> Optional[float]:
        """Lấy giá trị thực tế từ VNINDEX data"""
        if self.vnindex_close is None:
            return None
        forecast_ts = pd.Timestamp(forecast_date)
        if forecast_ts in self.vnindex_close.index:
            return float(self.vnindex_close.loc[forecast_ts])
        return None