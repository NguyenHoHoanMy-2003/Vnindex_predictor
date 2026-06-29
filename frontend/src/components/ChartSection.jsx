import React from 'react';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  Filler
} from 'chart.js';
import { Line } from 'react-chartjs-2';
import { FaChartLine } from 'react-icons/fa';

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  Filler
);

function ChartSection({ data, forecastResult, uploadedData, history }) {
  const isDarkMode = window.matchMedia('(prefers-color-scheme: dark)').matches;
  
  // Ưu tiên dùng dữ liệu upload, nếu không có thì dùng data mặc định
  let labels = [];
  let values = [];
  
  if (uploadedData && uploadedData.length > 0) {
    labels = uploadedData.map(item => item.Date || item.Ngày);
    values = uploadedData.map(item => parseFloat(item.Close || item['Lần cuối'] || 0));
    console.log('[Chart] Using uploaded data:', uploadedData.length, 'points');
  } else if (data?.labels && data?.labels.length > 0) {
    labels = data.labels;
    values = data.values;
    console.log('[Chart] Using default data:', labels.length, 'points');
  }
  
  // Tạo dữ liệu cơ bản
  let chartLabels = [...labels];
  let chartValues = [...values];
  
  // === Lấy tất cả dự đoán từ history và forecastResult ===
  const ardlPoints = [];
  const lstmPoints = [];
  const actualPoints = [];
  
  // Lấy dự đoán mới nhất từ forecastResult
  if (forecastResult && forecastResult.predicted_value !== null && forecastResult.predicted_value !== undefined) {
    const forecastDate = forecastResult.forecast_date || 'T+1';
    const forecastValue = forecastResult.predicted_value;
    const actualValue = forecastResult.actual_value;
    const modelType = forecastResult.model_type || 'both';
    
    // Thêm vào danh sách theo model
    if (modelType === 'ardl' || modelType === 'both') {
      ardlPoints.push({
        date: forecastDate,
        value: forecastValue,
        isNew: true,
        actualValue: actualValue
      });
    }
    if (modelType === 'lstm' || modelType === 'both') {
      lstmPoints.push({
        date: forecastDate,
        value: forecastValue,
        isNew: true,
        actualValue: actualValue
      });
    }
  }
  
  // Lấy dự đoán từ history
  if (history && history.length > 0) {
    history.forEach(entry => {
      if (entry.predicted_value !== null && entry.predicted_value !== undefined) {
        const point = {
          date: entry.forecast_date,
          value: entry.predicted_value,
          isNew: false,
          actualValue: entry.actual_value,
          modelType: entry.model_type
        };
        
        if (entry.model_type === 'ardl') {
          ardlPoints.push(point);
        } else if (entry.model_type === 'lstm') {
          lstmPoints.push(point);
        }
      }
    });
  }
  
  // Thêm các điểm dự đoán vào chart
  const allForecastPoints = [...ardlPoints, ...lstmPoints];
  
  allForecastPoints.forEach(point => {
    if (!chartLabels.includes(point.date)) {
      chartLabels.push(point.date);
      chartValues.push(point.value);
    } else {
      const index = chartLabels.indexOf(point.date);
      chartValues[index] = point.value;
    }
  });
  
  // Nếu không có dữ liệu
  if (chartLabels.length === 0) {
    return (
      <div className="card">
        <h2 className="card-title">
          <FaChartLine /> Price Chart
        </h2>
        <div className="empty-state" style={{ padding: '40px', textAlign: 'center' }}>
          <p style={{ opacity: 0.6 }}>No data available. Please upload a CSV file or run a forecast.</p>
        </div>
      </div>
    );
  }
  
  // Tạo dataset chính
  const datasets = [
    {
      label: 'VN-INDEX Close Price',
      data: chartValues,
      borderColor: '#aa3bff',
      backgroundColor: 'rgba(170, 59, 255, 0.08)',
      fill: true,
      tension: 0.3,
      pointRadius: 0.5,
      pointHoverRadius: 4,
      pointBackgroundColor: '#aa3bff',
    }
  ];
  
  // === Tạo dataset cho ARDL (màu đỏ) ===
  if (ardlPoints.length > 0) {
    const ardlData = chartLabels.map((label) => {
      const point = ardlPoints.find(p => p.date === label);
      return point ? point.value : null;
    });
    
    datasets.push({
      label: '🔴 ARDL Forecast',
      data: ardlData,
      borderColor: 'transparent',
      backgroundColor: 'transparent',
      pointRadius: function(context) {
        const index = context.dataIndex;
        if (ardlData[index] !== null && ardlData[index] !== undefined) {
          const point = ardlPoints.find(p => p.date === chartLabels[index]);
          return point?.isNew ? 14 : 10;
        }
        return 0;
      },
      pointBackgroundColor: function(context) {
        const index = context.dataIndex;
        if (ardlData[index] !== null && ardlData[index] !== undefined) {
          const point = ardlPoints.find(p => p.date === chartLabels[index]);
          return point?.isNew ? '#dc2626' : '#ef4444'; // Đỏ đậm cho mới, đỏ cho cũ
        }
        return 'transparent';
      },
      pointBorderColor: function(context) {
        const index = context.dataIndex;
        if (ardlData[index] !== null && ardlData[index] !== undefined) {
          return '#ffffff';
        }
        return 'transparent';
      },
      pointBorderWidth: function(context) {
        const index = context.dataIndex;
        if (ardlData[index] !== null && ardlData[index] !== undefined) {
          return 2;
        }
        return 0;
      },
      pointHoverRadius: function(context) {
        const index = context.dataIndex;
        if (ardlData[index] !== null && ardlData[index] !== undefined) {
          const point = ardlPoints.find(p => p.date === chartLabels[index]);
          return point?.isNew ? 18 : 14;
        }
        return 0;
      },
      pointHoverBackgroundColor: function(context) {
        const index = context.dataIndex;
        if (ardlData[index] !== null && ardlData[index] !== undefined) {
          const point = ardlPoints.find(p => p.date === chartLabels[index]);
          return point?.isNew ? '#dc2626' : '#ef4444';
        }
        return 'transparent';
      },
      pointHoverBorderColor: '#ffffff',
      pointHoverBorderWidth: 3,
      fill: false,
      tension: 0.3,
      order: 0,
    });
  }
  
  // === Tạo dataset cho LSTM (màu hồng) ===
  if (lstmPoints.length > 0) {
    const lstmData = chartLabels.map((label) => {
      const point = lstmPoints.find(p => p.date === label);
      return point ? point.value : null;
    });
    
    datasets.push({
      label: '🩷 LSTM Forecast',
      data: lstmData,
      borderColor: 'transparent',
      backgroundColor: 'transparent',
      pointRadius: function(context) {
        const index = context.dataIndex;
        if (lstmData[index] !== null && lstmData[index] !== undefined) {
          const point = lstmPoints.find(p => p.date === chartLabels[index]);
          return point?.isNew ? 14 : 10;
        }
        return 0;
      },
      pointBackgroundColor: function(context) {
        const index = context.dataIndex;
        if (lstmData[index] !== null && lstmData[index] !== undefined) {
          const point = lstmPoints.find(p => p.date === chartLabels[index]);
          return point?.isNew ? '#db2777' : '#ec4899'; // Hồng đậm cho mới, hồng cho cũ
        }
        return 'transparent';
      },
      pointBorderColor: function(context) {
        const index = context.dataIndex;
        if (lstmData[index] !== null && lstmData[index] !== undefined) {
          return '#ffffff';
        }
        return 'transparent';
      },
      pointBorderWidth: function(context) {
        const index = context.dataIndex;
        if (lstmData[index] !== null && lstmData[index] !== undefined) {
          return 2;
        }
        return 0;
      },
      pointHoverRadius: function(context) {
        const index = context.dataIndex;
        if (lstmData[index] !== null && lstmData[index] !== undefined) {
          const point = lstmPoints.find(p => p.date === chartLabels[index]);
          return point?.isNew ? 18 : 14;
        }
        return 0;
      },
      pointHoverBackgroundColor: function(context) {
        const index = context.dataIndex;
        if (lstmData[index] !== null && lstmData[index] !== undefined) {
          const point = lstmPoints.find(p => p.date === chartLabels[index]);
          return point?.isNew ? '#db2777' : '#ec4899';
        }
        return 'transparent';
      },
      pointHoverBorderColor: '#ffffff',
      pointHoverBorderWidth: 3,
      fill: false,
      tension: 0.3,
      order: 0,
    });
  }
  
  // === Dataset cho điểm thực tế (màu xanh) ===
  // Gom tất cả actual values từ cả ardl và lstm
  const allActualPoints = [];
  ardlPoints.forEach(p => {
    if (p.actualValue !== null && p.actualValue !== undefined) {
      allActualPoints.push({ date: p.date, value: p.actualValue });
    }
  });
  lstmPoints.forEach(p => {
    if (p.actualValue !== null && p.actualValue !== undefined) {
      const exists = allActualPoints.some(a => a.date === p.date && a.value === p.actualValue);
      if (!exists) {
        allActualPoints.push({ date: p.date, value: p.actualValue });
      }
    }
  });
  
  if (allActualPoints.length > 0) {
    const actualData = chartLabels.map((label) => {
      const point = allActualPoints.find(p => p.date === label);
      return point ? point.value : null;
    });
    
    datasets.push({
      label: '📊 Actual',
      data: actualData,
      borderColor: 'transparent',
      backgroundColor: 'transparent',
      pointRadius: function(context) {
        const index = context.dataIndex;
        if (actualData[index] !== null && actualData[index] !== undefined) {
          return 10;
        }
        return 0;
      },
      pointBackgroundColor: function(context) {
        const index = context.dataIndex;
        if (actualData[index] !== null && actualData[index] !== undefined) {
          return '#10b981';
        }
        return 'transparent';
      },
      pointBorderColor: function(context) {
        const index = context.dataIndex;
        if (actualData[index] !== null && actualData[index] !== undefined) {
          return '#ffffff';
        }
        return 'transparent';
      },
      pointBorderWidth: function(context) {
        const index = context.dataIndex;
        if (actualData[index] !== null && actualData[index] !== undefined) {
          return 2;
        }
        return 0;
      },
      pointHoverRadius: 14,
      pointHoverBackgroundColor: '#10b981',
      pointHoverBorderColor: '#ffffff',
      pointHoverBorderWidth: 3,
      fill: false,
      tension: 0.3,
      order: 0,
    });
  }

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: 'top',
        labels: {
          usePointStyle: true,
          padding: 20,
          color: isDarkMode ? '#9ca3af' : '#6b6375',
          font: {
            size: 13
          }
        }
      },
      tooltip: {
        mode: 'index',
        intersect: false,
        callbacks: {
          label: function(context) {
            let label = context.dataset.label || '';
            if (context.parsed.y !== null && context.parsed.y !== undefined) {
              label += ': ' + context.parsed.y.toFixed(2);
            }
            return label;
          },
          afterBody: function(tooltipItems) {
            const forecastItem = tooltipItems.find(item => 
              item.dataset.label && (
                item.dataset.label.includes('ARDL') || 
                item.dataset.label.includes('LSTM')
              )
            );
            if (forecastItem && forecastItem.parsed.y !== null) {
              const index = forecastItem.dataIndex;
              const label = chartLabels[index];
              const isArdl = forecastItem.dataset.label.includes('ARDL');
              const isLstm = forecastItem.dataset.label.includes('LSTM');
              const modelName = isArdl ? 'ARDL' : isLstm ? 'LSTM' : '';
              return [
                '─────────────────',
                `📈 ${modelName}: ${forecastItem.parsed.y.toFixed(2)}`,
                `📅 Ngày: ${label}`
              ];
            }
            return null;
          }
        }
      }
    },
    scales: {
      x: {
        grid: { display: false },
        ticks: {
          maxTicksLimit: 30,
          maxRotation: 45,
          minRotation: 30,
          color: isDarkMode ? '#9ca3af' : '#6b6375',
          font: {
            size: 10
          }
        }
      },
      y: {
        grid: { color: isDarkMode ? 'rgba(255,255,255,0.05)' : 'rgba(0,0,0,0.05)' },
        ticks: {
          callback: function(value) {
            return value.toFixed(0);
          },
          color: isDarkMode ? '#9ca3af' : '#6b6375',
        }
      }
    },
    interaction: {
      intersect: false,
      mode: 'index',
    }
  };

  const dataSource = uploadedData && uploadedData.length > 0 ? '📁 Uploaded' : '📊 Default';
  const dataCount = chartLabels.length;
  const totalForecasts = ardlPoints.length + lstmPoints.length;

  return (
    <div className="card">
      <h2 className="card-title">
        <FaChartLine /> Price Chart
        <span style={{ fontSize: '12px', fontWeight: 'normal', opacity: 0.6, marginLeft: '8px' }}>
          ({dataCount} data points • {dataSource})
          {ardlPoints.length > 0 && (
            <span style={{ 
              marginLeft: '8px', 
              color: '#ef4444',
              fontWeight: 600,
              fontSize: '13px'
            }}>
              ● ARDL: {ardlPoints.length}
            </span>
          )}
          {lstmPoints.length > 0 && (
            <span style={{ 
              marginLeft: '8px', 
              color: '#ec4899',
              fontWeight: 600,
              fontSize: '13px'
            }}>
              ● LSTM: {lstmPoints.length}
            </span>
          )}
        </span>
      </h2>
      <div className="chart-wrapper">
        <Line data={{ labels: chartLabels, datasets }} options={options} />
      </div>
      
      {/* Legend cho màu sắc */}
      {(ardlPoints.length > 0 || lstmPoints.length > 0) && (
        <div style={{
          marginTop: '8px',
          display: 'flex',
          justifyContent: 'center',
          gap: '20px',
          flexWrap: 'wrap',
          fontSize: '12px',
          opacity: 0.7
        }}>
          <span style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
            <span style={{ display: 'inline-block', width: '12px', height: '12px', borderRadius: '50%', background: '#ef4444', border: '1px solid white' }}></span>
            ARDL (Đỏ)
          </span>
          <span style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
            <span style={{ display: 'inline-block', width: '12px', height: '12px', borderRadius: '50%', background: '#ec4899', border: '1px solid white' }}></span>
            LSTM (Hồng)
          </span>
          <span style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
            <span style={{ display: 'inline-block', width: '12px', height: '12px', borderRadius: '50%', background: '#10b981', border: '1px solid white' }}></span>
            Thực tế
          </span>
        </div>
      )}
    </div>
  );
}

export default ChartSection;