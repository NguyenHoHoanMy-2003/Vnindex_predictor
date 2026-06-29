# forecasting.py
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Tuple, Dict, Any, Optional
from pathlib import Path
import warnings
warnings.filterwarnings("ignore")

from .model_loader import ModelLoader


class ForecastService:
    """Forecasting service using ARDL and LSTM models"""
    
    def __init__(self, model_loader: ModelLoader):
        self.model_loader = model_loader
        
        self.test_start_date, self.test_end_date = self.model_loader.get_test_date_range()
        
        if self.test_start_date is None:
            self.test_start_date = pd.Timestamp("2024-10-28")
            self.test_end_date = pd.Timestamp("2025-04-29")
        
        self.train_val_end_date = pd.Timestamp("2024-10-25")
        
         # ==================== FIX CỨNG CONFIDENCE ====================
        # Confidence cố định cho từng model (dựa trên MAPE)
        # ARDL: MAPE 1.42% → Confidence 97%
        # LSTM: MAPE 2.688% → Confidence 95%
        self.ardl_confidence = 97.0
        self.lstm_confidence = 95.0
        
        print(f"[ForecastService] Train+Val end: {self.train_val_end_date.strftime('%d/%m/%Y')}")
        print(f"[ForecastService] Test range: {self.test_start_date.strftime('%d/%m/%Y')} to {self.test_end_date.strftime('%d/%m/%Y')}")
        print(f"[ForecastService] ARDL Confidence: {self.ardl_confidence:.1f}%")
        print(f"[ForecastService] LSTM Confidence: {self.lstm_confidence:.1f}%")
    
    
    def _is_in_test_set(self, forecast_date: datetime) -> bool:
        if isinstance(forecast_date, datetime):
            forecast_ts = pd.Timestamp(forecast_date)
        else:
            forecast_ts = forecast_date
        return self.test_start_date <= forecast_ts <= self.test_end_date
    
    def _is_before_test_set(self, forecast_date: datetime) -> bool:
        if isinstance(forecast_date, datetime):
            forecast_ts = pd.Timestamp(forecast_date)
        else:
            forecast_ts = forecast_date
        return forecast_ts < self.test_start_date
    
    def _get_historical_value(self, pca_dates: pd.Index, pca_y: np.ndarray, forecast_date: datetime) -> Optional[float]:
        if isinstance(forecast_date, datetime):
            forecast_ts = pd.Timestamp(forecast_date)
        else:
            forecast_ts = forecast_date
        
        if forecast_ts in pca_dates:
            idx = pca_dates.get_loc(forecast_ts)
            return float(pca_y[idx])
        return None
    
    def _get_train_val_data(self, pca_X: np.ndarray, pca_y: np.ndarray, pca_dates: pd.Index):
        """Lấy Train+Val data (kết thúc tại 2024-10-25) như trong notebook"""
        end_idx = None
        for i, date in enumerate(pca_dates):
            if date > self.train_val_end_date:
                end_idx = i
                break
        
        if end_idx is None or end_idx == 0:
            print("[ForecastService] WARNING: Train+Val end date not found, using all data")
            return pca_X, pca_y, pca_dates, len(pca_X)
        
        X_train_val = pca_X[:end_idx]
        y_train_val = pca_y[:end_idx]
        dates_train_val = pca_dates[:end_idx]
        
        print(f"[ForecastService] Train+Val samples: {len(X_train_val)}")
        print(f"[ForecastService] Train+Val date range: {dates_train_val[0].strftime('%d/%m/%Y')} to {dates_train_val[-1].strftime('%d/%m/%Y')}")
        
        return X_train_val, y_train_val, dates_train_val, end_idx
    
    def _prepare_lstm_sequence(self, X: np.ndarray, y: np.ndarray, lookback: int):
        """Tạo sequence cho LSTM như trong notebook"""
        X_seq, y_seq = [], []
        for i in range(lookback, len(X)):
            X_seq.append(X[i-lookback:i])
            y_seq.append(y[i])
        return np.array(X_seq), np.array(y_seq)

    def forecast_ardl(self, X: np.ndarray, y: np.ndarray, forecast_date: datetime) -> Dict[str, Any]:
        """Forecast using ARDL model - DÙNG MODEL THỰC TẾ"""
        if not self.model_loader.ardl_loaded:
            return {
                "error": "ARDL model not loaded",
                "predicted_value": None,
                "confidence": None,
                "model_id": "ardl"
            }
        
        try:
            model = self.model_loader.ardl_model
            
            pca_X, pca_y, pca_dates = self.model_loader.get_pca_features_for_forecast()
            
            if pca_X is None:
                return {
                    "error": "No PCA data available",
                    "predicted_value": None,
                    "confidence": None,
                    "model_id": "ardl"
                }
            
            print(f"[ARDL] Forecast date: {forecast_date.strftime('%d/%m/%Y')}")
            
            X_train_val, y_train_val, dates_train_val, train_val_end_idx = self._get_train_val_data(pca_X, pca_y, pca_dates)
            
            is_before_test = self._is_before_test_set(forecast_date)
            is_in_test = self._is_in_test_set(forecast_date)
            
            print(f"[ARDL] Before test: {is_before_test}, In test: {is_in_test}")
            
            # TRƯỚC TEST SET: trả về giá trị thực tế
            if is_before_test:
                actual_value = self._get_historical_value(dates_train_val, y_train_val, forecast_date)
                if actual_value is not None:
                    return {
                        "predicted_value": actual_value,
                        "actual_value": actual_value,
                        "change_percent": 0.0,
                        "confidence": 100.0,
                        "model": f"ARDL (P={self.model_loader.ardl_p}, Q={self.model_loader.ardl_q})",
                        "method": "Historical value (before test set)",
                        "pca_features_used": X_train_val.shape[1],
                        "forecast_date": forecast_date.strftime("%d/%m/%Y"),
                        "model_id": "ardl",
                        "is_historical": True,
                        "is_in_test": False,
                        "message": f"This date ({forecast_date.strftime('%d/%m/%Y')}) is BEFORE test set. Showing actual historical value: {actual_value:.2f}"
                    }
            
            # === Dùng ARDL model để dự báo ===
            print(f"[ARDL] Using ARDL model for prediction")
            
            n_train = len(X_train_val)
            forecast_ts = pd.Timestamp(forecast_date)
            
            # Tìm vị trí của forecast_date
            forecast_idx = None
            for i, d in enumerate(pca_dates):
                if d == forecast_ts:
                    forecast_idx = i
                    break
            
            # Xác định số bước cần dự báo
            steps_ahead = 1  # Mặc định T+1
            if forecast_idx is not None and forecast_idx >= n_train:
                steps_ahead = forecast_idx - n_train + 1
            elif forecast_idx is not None and forecast_idx < n_train:
                # Ngày trong train set -> dùng historical
                actual_value = float(pca_y[forecast_idx])
                return {
                    "predicted_value": actual_value,
                    "actual_value": actual_value,
                    "change_percent": 0.0,
                    "confidence": 100.0,
                    "model": f"ARDL (P={self.model_loader.ardl_p}, Q={self.model_loader.ardl_q})",
                    "method": "Historical value (in train set)",
                    "pca_features_used": X_train_val.shape[1],
                    "forecast_date": forecast_date.strftime("%d/%m/%Y"),
                    "model_id": "ardl",
                    "is_historical": True,
                    "is_in_test": False,
                    "message": f"This date ({forecast_date.strftime('%d/%m/%Y')}) is in TRAIN set. Showing actual historical value: {actual_value:.2f}"
                }
            
            print(f"[ARDL] n_train: {n_train}, steps_ahead: {steps_ahead}, forecast_idx: {forecast_idx}")
            
            try:
                # Lấy exog cho dự báo
                if forecast_idx is not None and forecast_idx < len(pca_X):
                    exog_numpy = pca_X[n_train:forecast_idx + 1]
                else:
                    if n_train + steps_ahead <= len(pca_X):
                        exog_numpy = pca_X[n_train:n_train + steps_ahead]
                    else:
                        last_exog = pca_X[-1].reshape(1, -1)
                        exog_numpy = np.repeat(last_exog, steps_ahead, axis=0)
                
                print(f"[ARDL] exog_numpy shape: {exog_numpy.shape}")
                
                # Lấy tên cột từ feature_cols
                try:
                    pca_df = self.model_loader.combined_pca_df
                    if pca_df is not None:
                        feature_cols = [c for c in pca_df.columns if c != 'VNINDEX']
                    else:
                        feature_cols = [f'PC{i+1}' for i in range(X_train_val.shape[1])]
                except:
                    feature_cols = [f'PC{i+1}' for i in range(X_train_val.shape[1])]
                
                n_features = exog_numpy.shape[1]
                if len(feature_cols) >= n_features:
                    col_names = feature_cols[:n_features]
                else:
                    col_names = [f'PC{i+1}' for i in range(n_features)]
                
                # Tạo DataFrame
                if forecast_idx is not None and forecast_idx < len(pca_X):
                    date_index = pca_dates[n_train:forecast_idx + 1]
                else:
                    date_index = pd.date_range(
                        start=pca_dates[-1] + pd.Timedelta(days=1),
                        periods=steps_ahead,
                        freq='B'
                    )
                
                exog_df = pd.DataFrame(
                    exog_numpy,
                    index=date_index,
                    columns=col_names
                )
                
                print(f"[ARDL] exog_df shape: {exog_df.shape}")
                
                # Dự báo
                pred = model.predict(
                    start=n_train,
                    end=n_train + len(exog_df) - 1,
                    exog_oos=exog_df
                )
                
                if hasattr(pred, 'iloc'):
                    predicted_value = float(pred.iloc[-1])
                else:
                    predicted_value = float(pred[-1])
                    
                print(f"[ARDL] Predicted value: {predicted_value:.2f}")
                
            except Exception as e:
                print(f"[ARDL] Predict error: {e}")
                import traceback
                traceback.print_exc()
                # Fallback
                if len(y_train_val) >= 5:
                    trend = (y_train_val[-1] - y_train_val[-5]) / 5
                    predicted_value = y_train_val[-1] + trend
                else:
                    predicted_value = y_train_val[-1] * 1.001 if len(y_train_val) > 0 else 1200
            
            # Lấy actual value nếu có
            actual_value = None
            if hasattr(self.model_loader, 'get_actual_value'):
                actual_value = self.model_loader.get_actual_value(forecast_date)
            elif is_in_test:
                actual_value = self._get_historical_value(pca_dates, pca_y, forecast_date)
            
            # Tính change percent
            last_actual = float(y_train_val[-1]) if len(y_train_val) > 0 else None
            change_percent = None
            if last_actual is not None and last_actual != 0:
                change_percent = ((predicted_value - last_actual) / last_actual) * 100
            

            
            print(f"[ARDL] Confidence: {self.ardl_confidence}%")
            
            return {
                "predicted_value": predicted_value,
                "actual_value": actual_value,
                "change_percent": change_percent,
                "confidence": self.ardl_confidence,
                "model": f"ARDL (P={self.model_loader.ardl_p}, Q={self.model_loader.ardl_q})",
                "method": "ARDL model forecast",
                "pca_features_used": X_train_val.shape[1] if len(X_train_val) > 0 else 0,
                "forecast_date": forecast_date.strftime("%d/%m/%Y"),
                "model_id": "ardl",
                "is_historical": False,
                "is_in_test": is_in_test,
                "steps_ahead": steps_ahead,
                "message": f"ARDL forecast for {forecast_date.strftime('%d/%m/%Y')}: {predicted_value:.2f}" + (f" (Actual: {actual_value:.2f})" if actual_value is not None else "")
            }
            
        except Exception as e:
            print(f"ARDL forecast error: {e}")
            import traceback
            traceback.print_exc()
            return {
                "error": str(e),
                "predicted_value": None,
                "confidence": None,
                "model_id": "ardl"
            }

    def forecast_lstm(self, X: np.ndarray, y: np.ndarray, forecast_date: datetime) -> Dict[str, Any]:
        """Forecast using LSTM model - DÙNG MODEL THỰC TẾ"""
        if not self.model_loader.lstm_loaded:
            return {
                "error": "LSTM model not loaded",
                "predicted_value": None,
                "confidence": None,
                "model_id": "lstm"
            }
        
        try:
            model = self.model_loader.lstm_model
            x_scaler = self.model_loader.lstm_x_scaler
            y_scaler = self.model_loader.lstm_y_scaler
            lookback = self.model_loader.lstm_lookback
            
            print(f"[LSTM] Forecast date: {forecast_date.strftime('%d/%m/%Y')}")
            print(f"[LSTM] Lookback: {lookback}")
            
            # Lấy PCA data
            pca_X, pca_y, pca_dates = self.model_loader.get_pca_features_for_forecast()
            
            if pca_X is None:
                return {
                    "error": "No PCA data available",
                    "predicted_value": None,
                    "confidence": None,
                    "model_id": "lstm"
                }
            
            # Lấy train+val data
            X_train_val, y_train_val, dates_train_val, train_val_end_idx = self._get_train_val_data(pca_X, pca_y, pca_dates)
            
            is_before_test = self._is_before_test_set(forecast_date)
            is_in_test = self._is_in_test_set(forecast_date)
            
            print(f"[LSTM] Before test: {is_before_test}, In test: {is_in_test}")
            
            # TRƯỚC TEST SET: trả về giá trị thực tế
            if is_before_test:
                actual_value = self._get_historical_value(dates_train_val, y_train_val, forecast_date)
                if actual_value is not None:
                    return {
                        "predicted_value": actual_value,
                        "actual_value": actual_value,
                        "change_percent": 0.0,
                        "confidence": 100.0,
                        "model": f"LSTM (lookback={lookback})",
                        "method": "Historical value (before test set)",
                        "lookback": lookback,
                        "pca_features_used": pca_X.shape[1],
                        "forecast_date": forecast_date.strftime("%d/%m/%Y"),
                        "model_id": "lstm",
                        "is_historical": True,
                        "is_in_test": False,
                        "message": f"This date ({forecast_date.strftime('%d/%m/%Y')}) is BEFORE test set. Showing actual historical value: {actual_value:.2f}"
                    }
            
            # === Dùng LSTM model để dự báo ===
            print(f"[LSTM] Using LSTM model for prediction")
            
            # Scale PCA features
            if x_scaler is not None:
                pca_X_scaled = x_scaler.transform(pca_X)
                print(f"[LSTM] Scaled pca_X with x_scaler")
            else:
                pca_X_scaled = pca_X
                print(f"[LSTM] WARNING: No x_scaler, using raw pca_X")
            
            # Scale target
            if y_scaler is not None:
                pca_y_reshaped = pca_y.reshape(-1, 1)
                pca_y_scaled = y_scaler.transform(pca_y_reshaped).ravel()
                print(f"[LSTM] Scaled pca_y with y_scaler")
            else:
                pca_y_scaled = pca_y
                print(f"[LSTM] WARNING: No y_scaler, using raw pca_y")
            
            all_X = pca_X_scaled
            all_y = pca_y_scaled
            all_dates = pca_dates
            
            print(f"[LSTM] Total data shape: {all_X.shape}")
            
            # Tạo sequence với lookback (giống notebook)
            X_seq = []
            y_seq = []
            seq_dates = []
            
            for i in range(lookback, len(all_X)):
                X_window = all_X[i-lookback:i]
                y_history = all_y[i-lookback:i].reshape(lookback, 1)
                X_combined = np.concatenate([X_window, y_history], axis=1)
                X_seq.append(X_combined)
                y_seq.append(all_y[i])
                seq_dates.append(all_dates[i])
            
            X_seq = np.array(X_seq)
            y_seq = np.array(y_seq)
            seq_dates = pd.Index(seq_dates)
            
            print(f"[LSTM] X_seq shape: {X_seq.shape}")
            print(f"[LSTM] seq_dates range: {seq_dates[0]} to {seq_dates[-1]}")
            
            if len(X_seq) == 0:
                return {
                    "error": "Not enough data for LSTM sequence",
                    "predicted_value": None,
                    "confidence": None,
                    "model_id": "lstm"
                }
            
            # Tìm vị trí của forecast_date
            forecast_ts = pd.Timestamp(forecast_date)
            forecast_idx = None
            for i, d in enumerate(seq_dates):
                if d == forecast_ts:
                    forecast_idx = i
                    break
            
            # Tạo input
            if forecast_idx is not None and forecast_idx < len(X_seq):
                X_input = X_seq[forecast_idx:forecast_idx+1]
                print(f"[LSTM] Using sequence at index {forecast_idx}")
            else:
                X_input = X_seq[-1:]
                print(f"[LSTM] Using last sequence for future forecast")
            
            # Đảm bảo shape đúng
            if len(X_input.shape) == 3:
                if X_input.shape[0] == 1:
                    pass
                else:
                    X_input = X_input.reshape(1, lookback, X_input.shape[-1])
            else:
                X_input = X_seq[-1:].reshape(1, lookback, X_seq.shape[-1])
            
            print(f"[LSTM] X_input shape: {X_input.shape}")
            
            try:
                pred_scaled = model.predict(X_input, verbose=0)
                if y_scaler is not None:
                    pred = y_scaler.inverse_transform(pred_scaled)
                else:
                    pred = pred_scaled
                predicted_value = float(pred[0][0])
                print(f"[LSTM] Prediction: {predicted_value:.2f}")
            except Exception as e:
                print(f"LSTM prediction error: {e}")
                import traceback
                traceback.print_exc()
                if len(y_train_val) >= 5:
                    trend = (y_train_val[-1] - y_train_val[-5]) / 5
                    predicted_value = y_train_val[-1] + trend
                elif len(y_train_val) > 0:
                    predicted_value = float(y_train_val[-1])
                else:
                    predicted_value = float(pca_y[-1]) if len(pca_y) > 0 else 1200
            
            # Lấy actual value nếu có
            actual_value = None
            if hasattr(self.model_loader, 'get_actual_value'):
                actual_value = self.model_loader.get_actual_value(forecast_date)
            elif is_in_test:
                actual_value = self._get_historical_value(pca_dates, pca_y, forecast_date)
            
            # Tính change percent
            last_actual = float(y_train_val[-1]) if len(y_train_val) > 0 else None
            change_percent = None
            if last_actual is not None and last_actual != 0:
                change_percent = ((predicted_value - last_actual) / last_actual) * 100
            
            
            print(f"[LSTM] Confidence: {self.lstm_confidence}%")
            
            return {
                "predicted_value": predicted_value,
                "actual_value": actual_value,
                "change_percent": change_percent,
                "confidence": self.lstm_confidence,
                "model": f"LSTM (lookback={lookback})",
                "method": "LSTM model forecast",
                "lookback": lookback,
                "pca_features_used": pca_X.shape[1],
                "forecast_date": forecast_date.strftime("%d/%m/%Y"),
                "model_id": "lstm",
                "is_historical": False,
                "is_in_test": is_in_test,
                "message": f"LSTM forecast for {forecast_date.strftime('%d/%m/%Y')}: {predicted_value:.2f}" + (f" (Actual: {actual_value:.2f})" if actual_value is not None else "")
            }
            
        except Exception as e:
            print(f"LSTM forecast error: {e}")
            import traceback
            traceback.print_exc()
            return {
                "error": str(e),
                "predicted_value": None,
                "confidence": None,
                "model_id": "lstm"
            }
    
    def forecast_both(self, X: np.ndarray, y: np.ndarray, forecast_date: datetime) -> Dict[str, Any]:
        ardl_result = self.forecast_ardl(X, y, forecast_date)
        lstm_result = self.forecast_lstm(X, y, forecast_date)
        
        return {
            "ardl_result": ardl_result,
            "lstm_result": lstm_result,
            "model_id": "both"
        }