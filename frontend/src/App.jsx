import React, { useState, useEffect } from 'react';
import axios from 'axios';
import Dashboard from './components/Dashboard';
import UploadSection from './components/UploadSection';
import ChartSection from './components/ChartSection';
import DataTable from './components/DataTable';
import ForecastControls from './components/ForecastControls';
import ForecastResult from './components/ForecastResult';
import HistoryTable from './components/HistoryTable';
import './App.css';

const API_URL = 'http://localhost:8000';

// Cấu hình axios với CORS
axios.defaults.withCredentials = false;

function App() {
  const [uploadedData, setUploadedData] = useState(null);
  const [uploadedFileName, setUploadedFileName] = useState('');
  const [hasUploadedData, setHasUploadedData] = useState(false);
  const [chartData, setChartData] = useState(null);
  const [forecastResult, setForecastResult] = useState(null);
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(false);
  const [models, setModels] = useState([]);
  const [lastDate, setLastDate] = useState(null);

  useEffect(() => {
    const savedData = localStorage.getItem('uploadedData');
    if (savedData) {
      try {
        const parsed = JSON.parse(savedData);
        setUploadedData(parsed);
        setHasUploadedData(true);
        setUploadedFileName(parsed.fileName || 'uploaded_data.csv');
        
        if (parsed.data && parsed.data.length > 0) {
          const sortedData = [...parsed.data].sort((a, b) => {
            const dateA = new Date(a.Date || a.Ngày);
            const dateB = new Date(b.Date || b.Ngày);
            return dateA - dateB;
          });
          setChartData({
            labels: sortedData.map(d => d.Date || d.Ngày),
            values: sortedData.map(d => parseFloat(d.Close || d['Lần cuối'] || 0))
          });
          setUploadedData({
            ...parsed,
            data: sortedData
          });
        }
        console.log('✅ Loaded data from localStorage');
      } catch (e) {
        console.error('Failed to load from localStorage:', e);
        localStorage.removeItem('uploadedData');
      }
    }

    fetchModels();
    fetchHistory();
  }, []);

  useEffect(() => {
    if (uploadedData) {
      try {
        const dataToSave = {
          ...uploadedData,
          fileName: uploadedFileName
        };
        localStorage.setItem('uploadedData', JSON.stringify(dataToSave));
      } catch (e) {
        console.error('Failed to save to localStorage:', e);
      }
    }
  }, [uploadedData, uploadedFileName]);

  const fetchModels = async () => {
    try {
      const response = await axios.get(`${API_URL}/api/models`, {
        headers: {
          'Accept': 'application/json',
        }
      });
      setModels(response.data.models || []);
      console.log('✅ Models loaded:', response.data);
    } catch (error) {
      console.error('Failed to fetch models:', error);
      setModels([
        { id: 'ardl', name: 'ARDL', description: 'Autoregressive Distributed Lag with PCA' },
        { id: 'lstm', name: 'LSTM', description: 'Long Short-Term Memory with PCA' },
        { id: 'both', name: 'Both Models', description: 'Compare both models' }
      ]);
    }
  };

  const fetchHistory = async () => {
    try {
      const response = await axios.get(`${API_URL}/api/history`);
      setHistory(response.data.history || []);
    } catch (error) {
      console.error('Failed to fetch history:', error);
    }
  };

  // Trong handleUpload, đảm bảo lấy đúng ngày cuối cùng
  const handleUpload = async (file) => {
    setLoading(true);
    try {
      const formData = new FormData();
      formData.append('file', file);
      
      const response = await axios.post(`${API_URL}/api/upload`, formData, {
        headers: { 
          'Content-Type': 'multipart/form-data',
        },
        timeout: 60000,
      });
      
      console.log('[UPLOAD] Response:', response.data);
      
      if (response.data.success) {
        const data = response.data.data || response.data.preview || [];
        
        const sortedData = [...data].sort((a, b) => {
          const dateA = new Date(a.Date || a.Ngày);
          const dateB = new Date(b.Date || b.Ngày);
          return dateA - dateB;
        });
        
        // Lấy ngày cuối cùng
        if (sortedData.length > 0) {
          const lastItem = sortedData[sortedData.length - 1];
          const lastDateStr = lastItem.Date || lastItem.Ngày;
          setLastDate(lastDateStr);
          console.log('[App] Last date from data:', lastDateStr);
          console.log('[App] Last date type:', typeof lastDateStr);
        }
        
        const uploadData = {
          ...response.data,
          data: sortedData
        };
        
        setUploadedData(uploadData);
        setUploadedFileName(file.name);
        setHasUploadedData(true);
        
        // Cập nhật chart data
        setChartData({
          labels: sortedData.map(d => d.Date || d.Ngày),
          values: sortedData.map(d => parseFloat(d.Close || d['Lần cuối'] || 0))
        });
        
        // Reset forecast result khi upload mới
        setForecastResult(null);
        
        localStorage.setItem('uploadedData', JSON.stringify({
          ...uploadData,
          fileName: file.name
        }));
        
        alert(`✅ Upload successful! ${sortedData.length} lines of data have been downloaded.`);
      } else {
        alert('❌ Upload failed: ' + (response.data.error || 'Undefined error'));
      }
    } catch (error) {
      console.error('Upload failed:', error);
      if (error.response) {
        alert(`❌ Upload failed: ${error.response.data?.error || error.message}`);
      } else if (error.request) {
        alert('❌ Cannot connect to server. Please ensure the backend is running on port 8000.');
      } else {
        alert('❌ Upload failed: ' + error.message);
      }
    }
    setLoading(false);
  };

  const handleForecast = async (forecastDate, modelType) => {
    if (!uploadedData) {
      alert('⚠️ Please upload data first');
      return;
    }

    setLoading(true);
    try {
      console.log('[FORECAST] Sending request:', { forecastDate, modelType });
      
      const response = await axios.post(`${API_URL}/api/forecast`, {
        data: uploadedData.data,
        forecast_date: forecastDate || null,
        model_type: modelType,
        target_column: 'Close'
      }, {
        timeout: 60000,
        headers: {
          'Content-Type': 'application/json',
        }
      });
      
      console.log('[FORECAST] Response:', response.data);
      
      if (response.data.success) {
        setForecastResult(response.data);
        fetchHistory();
        alert('✅ Forecast completed successfully!');
      } else {
        alert('❌ Forecast failed: ' + (response.data.error || 'Undefined error'));
      }
    } catch (error) {
      console.error('Forecast failed:', error);
      if (error.response) {
        alert(`❌ Forecast failed: ${error.response.data?.error || error.message}`);
      } else if (error.request) {
        alert('❌ Cannot connect to server. Please ensure the backend is running on port 8000.');
      } else {
        alert('❌ Forecast failed: ' + error.message);
      }
    }
    setLoading(false);
  };

  // Trong handleClearUpload, reset lastDate
    const handleClearUpload = () => {
    localStorage.removeItem('uploadedData');
    setUploadedData(null);
    setUploadedFileName('');
    setHasUploadedData(false);
    setChartData(null);
    setForecastResult(null);
    setLastDate(null); // Reset lastDate
    alert('🗑️ Upload data has been deleted.');
  };

  return (
    <div className="app-container">
      <header className="header">
        <h1>📈 VN-Index Forecasting</h1>
        <p>ARDL &amp; LSTM with PCA</p>
      </header>

      <div className="main-layout">
        <div className="left-panel">
          <Dashboard 
            models={models}
            history={history}
            forecastResult={forecastResult}
          />
          
          <UploadSection 
            onUpload={handleUpload}
            loading={loading}
            onClear={handleClearUpload}
            hasData={hasUploadedData}
            fileName={uploadedFileName}
          />
          
          <ForecastControls 
          onForecast={handleForecast}
          loading={loading}
          models={models}
          hasData={hasUploadedData}
          lastDate={lastDate}
          />
        </div>

        <div className="right-panel">
          <ChartSection 
            data={chartData} 
            forecastResult={forecastResult}
            uploadedData={uploadedData?.data || []}
            history={history}
          />
          
          {uploadedData && uploadedData.data && uploadedData.data.length > 0 && (
            <DataTable data={uploadedData.data} />
          )}
          
          {forecastResult && (
            <ForecastResult result={forecastResult} />
          )}
          
          <HistoryTable history={history} />
        </div>
      </div>
    </div>
  );
}

export default App;