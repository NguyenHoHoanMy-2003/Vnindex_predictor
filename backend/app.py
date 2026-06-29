from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import pandas as pd
import numpy as np
import io
from datetime import datetime, timedelta
import json
import os
from pathlib import Path

from services.data_processor import DataProcessor
from services.forecasting import ForecastService
from services.model_loader import ModelLoader

app = FastAPI(title="VN-Index Forecasting API")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:5174",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5174",
        "*"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)


# Giới hạn kích thước file upload - 5MB
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse as StarletteJSONResponse

MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB

class FileSizeLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if request.method == "POST" and request.url.path == "/api/upload":
            content_length = request.headers.get("content-length")
            if content_length:
                try:
                    size = int(content_length)
                    if size > MAX_FILE_SIZE:
                        return StarletteJSONResponse(
                            status_code=413,
                            content={"error": f"File too large. Maximum size is 5MB. Your file is {size/(1024*1024):.2f}MB"}
                        )
                except:
                    pass
        
        response = await call_next(request)
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
        response.headers["Access-Control-Allow-Headers"] = "*"
        return response

app.add_middleware(FileSizeLimitMiddleware)

# SERVICES
model_loader = ModelLoader()
forecast_service = ForecastService(model_loader)
data_processor = DataProcessor()

# In-memory storage for history
forecast_history: List[Dict[str, Any]] = []


class ForecastRequest(BaseModel):
    data: Optional[List[Dict[str, Any]]] = None
    forecast_date: Optional[str] = None
    model_type: str
    target_column: str = "Close"


@app.get("/")
async def root():
    return {"message": "VN-Index Forecasting API", "status": "running"}


@app.get("/api/test")
async def test():
    return {"message": "CORS is working!"}


@app.options("/api/upload")
@app.options("/api/forecast")
async def options_handler():
    return JSONResponse(
        status_code=200,
        content={},
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, OPTIONS",
            "Access-Control-Allow-Headers": "*",
        }
    )


@app.post("/api/forecast")
async def forecast(request: ForecastRequest):
    try:
        print(f"[FORECAST] Received: model={request.model_type}, date={request.forecast_date}")
        
        pca_X, pca_y, pca_dates = model_loader.get_pca_features_for_forecast()
        
        if pca_X is None:
            return JSONResponse(
                status_code=400,
                content={
                    "success": False,
                    "message": "PCA data not available",
                    "forecast_date": request.forecast_date or "T+1",
                    "error": "No PCA data available. Please ensure cleaned_data.csv exists."
                }
            )
        
        # Xử lý ngày dự báo
        forecast_date = request.forecast_date
        if forecast_date:
            try:
                for fmt in ["%d/%m/%Y", "%Y/%m/%d", "%d-%m-%Y", "%Y-%m-%d"]:
                    try:
                        f_date = datetime.strptime(forecast_date, fmt)
                        break
                    except ValueError:
                        continue
                else:
                    raise ValueError("Invalid date format")
            except Exception as e:
                return JSONResponse(
                    status_code=400,
                    content={
                        "success": False,
                        "message": "Invalid date format",
                        "forecast_date": forecast_date,
                        "error": f"Invalid date format: {str(e)}"
                    }
                )
        else:
            if len(pca_dates) > 0:
                last_date = pca_dates[-1]
                if isinstance(last_date, pd.Timestamp):
                    last_date = last_date.to_pydatetime()
                f_date = last_date + timedelta(days=1)
                while f_date.weekday() >= 5:
                    f_date += timedelta(days=1)
                print(f"[FORECAST] T+1: {f_date.strftime('%d/%m/%Y')}")
            else:
                f_date = datetime.now() + timedelta(days=1)
                while f_date.weekday() >= 5:
                    f_date += timedelta(days=1)
        
        # Dự báo
        try:
            if request.model_type == "ardl":
                result = forecast_service.forecast_ardl(pca_X, pca_y, f_date)
                history_entries = [result]
            elif request.model_type == "lstm":
                result = forecast_service.forecast_lstm(pca_X, pca_y, f_date)
                history_entries = [result]
            elif request.model_type == "both":
                result = forecast_service.forecast_both(pca_X, pca_y, f_date)
                history_entries = []
                if result.get("ardl_result") and result["ardl_result"].get("predicted_value") is not None:
                    history_entries.append(result["ardl_result"])
                if result.get("lstm_result") and result["lstm_result"].get("predicted_value") is not None:
                    history_entries.append(result["lstm_result"])
            else:
                return JSONResponse(
                    status_code=400,
                    content={
                        "success": False,
                        "message": "Invalid model type",
                        "forecast_date": f_date.strftime("%d/%m/%Y"),
                        "error": f"Invalid model_type: {request.model_type}"
                    }
                )
        except Exception as e:
            print(f"[FORECAST] Model error: {e}")
            result = {
                "predicted_value": float(pca_y[-1]) * 1.001 if len(pca_y) > 0 else 1000,
                "confidence": 70.0,
                "model": "Fallback",
                "method": "Simple forecast",
                "pca_features_used": pca_X.shape[1] if pca_X is not None else 0,
                "forecast_date": f_date.strftime("%d/%m/%Y"),
                "model_id": "fallback",
                "message": "Fallback forecast"
            }
            history_entries = [result]
        
        # Lưu lịch sử
        for entry in history_entries:
            if entry.get("predicted_value") is not None:
                change_percent = entry.get("change_percent")
                direction = None
                if change_percent is not None:
                    if change_percent > 0:
                        direction = "up"
                    elif change_percent < 0:
                        direction = "down"
                
                # Lấy message từ entry
                message = entry.get("message", "Forecast completed")
                is_historical = entry.get("is_historical", False)
                is_in_test = entry.get("is_in_test", False)
                
                history_entry = {
                    "timestamp": datetime.now().isoformat(),
                    "forecast_date": f_date.strftime("%d/%m/%Y"),
                    "model_type": entry.get("model_id", request.model_type),
                    "predicted_value": entry.get("predicted_value"),
                    "actual_value": entry.get("actual_value"),
                    "change_percent": change_percent,
                    "confidence": entry.get("confidence", 80.0),
                    "direction": direction,
                    "data_points": len(pca_X) if pca_X is not None else 0,
                    "message": message,
                    "is_historical": is_historical,
                    "is_in_test": is_in_test
                }
                forecast_history.append(history_entry)
                print(f"[FORECAST] Saved history: {history_entry}")
        
        # Xác định message chính để hiển thị
        main_message = "Forecast completed successfully"
        if request.model_type == "both":
            ardl_hist = result.get("ardl_result", {}).get("is_historical", False)
            lstm_hist = result.get("lstm_result", {}).get("is_historical", False)
            ardl_in_test = result.get("ardl_result", {}).get("is_in_test", False)
            lstm_in_test = result.get("lstm_result", {}).get("is_in_test", False)
            
            if ardl_hist and lstm_hist:
                main_message = f"This date ({f_date.strftime('%d/%m/%Y')}) is BEFORE test set. Showing actual historical values."
            elif ardl_hist:
                main_message = f"ARDL: Historical value (before test). LSTM: Forecast for {f_date.strftime('%d/%m/%Y')}"
            elif lstm_hist:
                main_message = f"LSTM: Historical value (before test). ARDL: Forecast for {f_date.strftime('%d/%m/%Y')}"
            elif ardl_in_test or lstm_in_test:
                main_message = f"Forecast for {f_date.strftime('%d/%m/%Y')} (in test set)"
            else:
                main_message = f"Forecast for {f_date.strftime('%d/%m/%Y')}"
        else:
            is_historical = result.get("is_historical", False)
            is_in_test = result.get("is_in_test", False)
            
            if is_historical:
                main_message = result.get("message", f"This date ({f_date.strftime('%d/%m/%Y')}) is BEFORE test set. Showing actual historical value.")
            elif is_in_test:
                main_message = f"Forecast for {f_date.strftime('%d/%m/%Y')} (in test set)"
            else:
                main_message = f"Forecast for {f_date.strftime('%d/%m/%Y')}"
        
        return {
            "success": True,
            "message": main_message,
            "forecast_date": f_date.strftime("%d/%m/%Y"),
            "model_type": request.model_type,
            "result": result
        }
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "message": "Forecast failed",
                "forecast_date": request.forecast_date or "T+1",
                "error": str(e)
            }
        )


@app.get("/api/history")
async def get_history(limit: int = 50):
    return {"history": forecast_history[-limit:]}


@app.delete("/api/history")
async def clear_history():
    forecast_history.clear()
    return {"message": "History cleared"}


# app.py (chỉ phần cần sửa - hàm get_models)
@app.get("/api/models")
async def get_models():
    pca_features_count = 0
    stocks_count = 0
    
    if model_loader.combined_pca_df is not None:
        pca_features_count = model_loader.combined_pca_df.shape[1]
    
    if model_loader.vnindex_data is not None:
        stocks_count = model_loader.vnindex_data.shape[1]
    elif model_loader.combined_pca_df is not None:
        stocks_count = model_loader.combined_pca_df.shape[1]
    
    return {
        "models": [
            {"id": "ardl", "name": "ARDL", "description": "Autoregressive Distributed Lag with PCA"},
            {"id": "lstm", "name": "LSTM", "description": "Long Short-Term Memory with PCA"},
            {"id": "both", "name": "Both Models", "description": "Compare both models"}
        ],
        "status": {
            "ardl": model_loader.ardl_loaded,
            "lstm": model_loader.lstm_loaded,
            "pca": model_loader.pca_loaded
        },
        "pca_features": pca_features_count,
        "stocks_count": stocks_count,
        "test_range": {
            "start": model_loader.test_start_date.strftime("%d/%m/%Y") if model_loader.test_start_date else None,
            "end": model_loader.test_end_date.strftime("%d/%m/%Y") if model_loader.test_end_date else None
        }
    }


@app.post("/api/upload")
async def upload_data(file: UploadFile = File(...)):
    """Upload dữ liệu VNINDEX từ user"""
    try:
        print("[UPLOAD] Starting upload...")
        
        content = await file.read()
        file_size = len(content)
        print(f"[UPLOAD] File size: {file_size / 1024:.2f} KB")
        
        if file_size > MAX_FILE_SIZE:
            return JSONResponse(
                status_code=413,
                content={"error": f"File too large. Maximum size is 5MB. Your file is {file_size/(1024*1024):.2f}MB"}
            )
        
        content_str = content.decode('utf-8')
        print(f"[UPLOAD] First 200 chars: {content_str[:200]}")
        
        # Đọc CSV
        df = None
        for sep in [';', ',', '\t', '|']:
            try:
                df = pd.read_csv(
                    io.StringIO(content_str), 
                    sep=sep,
                    encoding='utf-8',
                    dtype=str,
                    on_bad_lines='skip'
                )
                if len(df.columns) > 1:
                    print(f"[UPLOAD] Read with separator: '{sep}', rows: {len(df)}")
                    break
            except Exception as e:
                continue
        
        if df is None or len(df.columns) <= 1:
            try:
                df = pd.read_csv(
                    io.StringIO(content_str), 
                    sep=None,
                    engine='python',
                    encoding='utf-8',
                    dtype=str,
                    on_bad_lines='skip'
                )
                print(f"[UPLOAD] Read with auto detect, rows: {len(df)}")
            except Exception as e:
                df = None
        
        if df is None or len(df.columns) <= 1:
            return JSONResponse(
                status_code=400,
                content={"error": "Invalid CSV format. Please check the file."}
            )
        
        df.columns = [str(col).strip() for col in df.columns]
        
        print(f"[UPLOAD] Columns found: {df.columns.tolist()}")
        print(f"[UPLOAD] Sample row: {df.iloc[0].tolist() if len(df) > 0 else 'empty'}")
        
        # Map columns
        column_mappings = {
            "Date": ["Date", "Ngày", "date", "ngày"],
            "Close": ["Close", "Lần cuối", "close", "lần cuối", "Last"],
            "Open": ["Open", "Mở", "open", "mở"],
            "High": ["High", "Cao", "high", "cao"],
            "Low": ["Low", "Thấp", "low", "thấp"],
            "Volume": ["Volume", "KL", "volume", "kl"],
            "Change_Percent": ["Change_Percent", "% Thay đổi (TV)", "change_percent", "% thay đổi", "Change"]
        }
        
        col_map = {}
        missing_cols = []
        
        for standard_name, possible_names in column_mappings.items():
            found = False
            for col in df.columns:
                if col in possible_names:
                    col_map[standard_name] = col
                    found = True
                    break
                col_lower = col.lower()
                for p_name in possible_names:
                    if col_lower == p_name.lower():
                        col_map[standard_name] = col
                        found = True
                        break
                if found:
                    break
            if not found:
                missing_cols.append(standard_name)
        
        if missing_cols:
            return JSONResponse(
                status_code=400,
                content={
                    "error": f"Missing columns: {missing_cols}",
                    "found_columns": df.columns.tolist(),
                    "required_columns": list(column_mappings.keys())
                }
            )
        
        df = df.rename(columns=col_map)
        
        # Clean dữ liệu
        numeric_cols = ["Close", "Open", "High", "Low", "Volume", "Change_Percent"]
        
        for col in numeric_cols:
            if col in df.columns:
                df[col] = df[col].astype(str)
                df[col] = df[col].str.replace(',', '', regex=False)
                df[col] = df[col].str.replace('%', '', regex=False)
                df[col] = df[col].str.replace('K', '', regex=False)
                df[col] = df[col].str.replace('M', '', regex=False)
                df[col] = df[col].str.replace(' ', '', regex=False)
                df[col] = pd.to_numeric(df[col], errors='coerce')
        
        if "Date" in df.columns:
            df["Date"] = pd.to_datetime(df["Date"], dayfirst=True, errors='coerce')
        
        # Xử lý NaN
        df = df.dropna(subset=["Date", "Close"])
        
        for col in numeric_cols:
            if col in df.columns:
                df[col] = df[col].fillna(0)
        
        df = df.sort_values("Date")
        df["Date"] = df["Date"].dt.strftime("%d/%m/%Y")
        
        print(f"[UPLOAD] After cleaning: {len(df)} rows")
        print(f"[UPLOAD] Date range: {df['Date'].iloc[0] if len(df) > 0 else 'empty'} -> {df['Date'].iloc[-1] if len(df) > 0 else 'empty'}")
        
        # Chuyển đổi records
        records = []
        for _, row in df.iterrows():
            record = {}
            for col in df.columns:
                val = row[col]
                if pd.isna(val):
                    record[col] = None
                elif isinstance(val, (np.floating, float)):
                    if np.isnan(val) or np.isinf(val):
                        record[col] = None
                    else:
                        record[col] = float(val)
                elif isinstance(val, (np.integer, int)):
                    record[col] = int(val)
                else:
                    record[col] = val
            records.append(record)
        
        return {
            "success": True,
            "message": "Data uploaded successfully",
            "rows": len(df),
            "columns": ["Date", "Close", "Open", "High", "Low", "Volume", "Change_Percent"],
            "preview": records[:5],
            "data": records
        }
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JSONResponse(
            status_code=500,
            content={"error": str(e)}
        )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )