# Application of Dimensionality Reduction and Deep Learning Techniques in Forecasting the VN-INDEX

Dự án sử dụng mô hình ARDL (Autoregressive Distributed Lag model ) và LSTM (Long Short-Term Memory) kết hợp với PCA (Principal Component Analysis) để dự báo chỉ số VN-Index.

## Yêu cầu hệ thống
+ Python : 3.11+
+ pip (Python package manager)
+ Git (optional)


## Cài đặt 
### 1. Clone repository (hoặc tải source code)
```bash
git clone <repository_url>
cd <project_folder>
```
### 2. Backend
```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```
### 3. Frontend
```bash
cd frontend
npm install
npm run dev
```
### Sau khi chạy web thì upload file VNIndex.csv có sẵn trong thư mục data ở backend 
