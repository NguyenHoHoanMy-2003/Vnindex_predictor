import React, { useState } from 'react';
import { FaCalendarAlt, FaRobot, FaPlay } from 'react-icons/fa';

function ForecastControls({ onForecast, loading, models, hasData, lastDate }) {
  const [selectedDate, setSelectedDate] = useState(''); // Mặc định trống
  const [selectedModel, setSelectedModel] = useState('both');

  const handleDateChange = (e) => {
    setSelectedDate(e.target.value);
  };

  const handleModelSelect = (modelId) => {
    setSelectedModel(modelId);
  };

  const getNextBusinessDay = (date) => {
    if (!date) return null;
    const nextDay = new Date(date);
    // Kiểm tra nếu date hợp lệ
    if (isNaN(nextDay.getTime())) return null;
    nextDay.setDate(nextDay.getDate() + 1);
    // Chuyển sang ngày làm việc nếu là cuối tuần
    while (nextDay.getDay() === 0 || nextDay.getDay() === 6) {
      nextDay.setDate(nextDay.getDate() + 1);
    }
    return nextDay;
  };

  const handleSubmit = () => {
    let dateToSend = selectedDate;
    
    // Nếu người dùng chưa nhập ngày, tự động lấy T+1 từ ngày cuối cùng của dữ liệu
    if (!dateToSend || dateToSend.trim() === '') {
      // KIỂM TRA: Nếu có lastDate thì dùng, không thì báo lỗi
      if (!lastDate) {
        console.error('[ForecastControls] ERROR: No lastDate available!');
        alert('⚠️ Không có dữ liệu để tính ngày dự báo. Vui lòng upload dữ liệu trước.');
        return;
      }
      
      // Dùng ngày cuối cùng của dữ liệu upload
      const baseDate = new Date(lastDate);
      // Kiểm tra ngày hợp lệ
      if (isNaN(baseDate.getTime())) {
        console.error('[ForecastControls] ERROR: Invalid lastDate!', lastDate);
        alert('⚠️ Ngày dữ liệu không hợp lệ. Vui lòng upload lại dữ liệu.');
        return;
      }
      
      console.log('[ForecastControls] Using lastDate from data:', lastDate);
      
      const nextDay = getNextBusinessDay(baseDate);
      if (!nextDay) {
        alert('⚠️ Không thể tính ngày dự báo.');
        return;
      }
      
      dateToSend = nextDay.toLocaleDateString('en-GB');
      // Cập nhật lại input để hiển thị
      setSelectedDate(dateToSend);
      console.log('[ForecastControls] Auto-generated date:', dateToSend);
    } else {
      console.log('[ForecastControls] User entered date:', dateToSend);
    }
    
    if (dateToSend && selectedModel) {
      onForecast(dateToSend, selectedModel);
    }
  };

  // Định nghĩa các model với màu sắc
  const modelOptions = [
    { id: 'ardl', name: 'ARDL', description: 'Autoregressive Distributed Lag', color: '#3b82f6', bgColor: 'rgba(59, 130, 246, 0.15)' },
    { id: 'lstm', name: 'LSTM', description: 'Long Short-Term Memory', color: '#8b5cf6', bgColor: 'rgba(139, 92, 246, 0.15)' },
    { id: 'both', name: 'Both', description: 'Compare both models', color: '#ec4899', bgColor: 'rgba(236, 72, 153, 0.15)' }
  ];
  // Cố định các ngày theo yêu cầu
  const t1Date = '30/04/2025';
  const maxDate = '29/04/2025';
  const minDate = '28/10/2022';
  // Hiển thị thông tin T+1
  const getNextDateDisplay = () => {
    if (!lastDate) {
      return 'N/A (upload data first)';
    }
    const baseDate = new Date(lastDate);
    if (isNaN(baseDate.getTime())) {
      return 'Invalid date format';
    }
    const nextDay = getNextBusinessDay(baseDate);
    if (!nextDay) {
      return 'Invalid date format';
    }
    return nextDay.toLocaleDateString('en-GB');
  };

  return (
    <div className="card">
      <h2 className="card-title">
        <FaRobot /> Forecast Controls
      </h2>

      <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
        {/* Model Selection - Button Group */}
        <div>
          <label style={{ fontSize: '13px', fontWeight: 500, display: 'block', marginBottom: '8px' }}>
            <FaRobot style={{ marginRight: '4px' }} />
            Select Model
          </label>
          <div style={{ 
            display: 'grid', 
            gridTemplateColumns: 'repeat(3, 1fr)', 
            gap: '8px'
          }}>
            {modelOptions.map(model => {
              const isActive = selectedModel === model.id;
              return (
                <button
                  key={model.id}
                  onClick={() => handleModelSelect(model.id)}
                  disabled={loading}
                  style={{
                    padding: '10px 8px',
                    borderRadius: 'var(--radius-sm)',
                    border: isActive ? `2px solid ${model.color}` : '2px solid var(--border)',
                    background: isActive ? model.bgColor : 'var(--bg)',
                    color: isActive ? model.color : 'var(--text)',
                    cursor: loading ? 'not-allowed' : 'pointer',
                    fontSize: '14px',
                    fontWeight: isActive ? 700 : 500,
                    transition: 'all 0.2s ease',
                    display: 'flex',
                    flexDirection: 'column',
                    alignItems: 'center',
                    gap: '2px',
                    opacity: loading ? 0.5 : 1,
                    position: 'relative'
                  }}
                >
                  <span style={{ fontSize: '16px' }}>{model.name}</span>
                  <span style={{ 
                    fontSize: '9px', 
                    opacity: 0.6, 
                    fontWeight: 400,
                    textAlign: 'center',
                    lineHeight: 1.2
                  }}>
                    {model.description}
                  </span>
                  {isActive && (
                    <span style={{
                      position: 'absolute',
                      top: '-6px',
                      right: '-6px',
                      background: model.color,
                      color: 'white',
                      borderRadius: '50%',
                      width: '18px',
                      height: '18px',
                      fontSize: '10px',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center'
                    }}>
                      ✓
                    </span>
                  )}
                </button>
              );
            })}
          </div>
        </div>

        {/* Date Selection */}
        <div>
          <label style={{ fontSize: '13px', fontWeight: 500, display: 'block', marginBottom: '4px' }}>
            <FaCalendarAlt style={{ marginRight: '4px' }} />
            Forecast Date (DD/MM/YYYY)
          </label>
          <input
            type="text"
            placeholder="DD/MM/YYYY"
            value={selectedDate}
            onChange={handleDateChange}
            style={{
              width: '100%',
              padding: '10px 12px',
              borderRadius: 'var(--radius-sm)',
              border: '1px solid var(--border)',
              background: 'var(--bg)',
              color: 'var(--text)',
              fontSize: '14px',
              outline: 'none',
              transition: 'border-color 0.2s'
            }}
            onFocus={(e) => e.target.style.borderColor = '#aa3bff'}
            onBlur={(e) => e.target.style.borderColor = 'var(--border)'}
            disabled={loading}
          />
          {/* Thông tin cố định */}
          <div style={{ 
            fontSize: '12px', 
            marginTop: '6px',
            display: 'flex',
            flexDirection: 'column',
            gap: '2px'
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
              <span></span>
              <span>The forecast for T+1 is <strong>{t1Date}</strong></span>
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '4px', opacity: 0.7 }}>
              <span></span>
              <span>Max: <strong>{maxDate}</strong></span>
            </div>  
            <div style={{ display: 'flex', alignItems: 'center', gap: '4px', opacity: 0.7 }}>
              <span></span>
              <span>Min: <strong>{minDate}</strong></span>
            </div>
          </div>
        </div>

        {/* Submit Button */}
        <button
          onClick={handleSubmit}
          disabled={loading || !hasData}
          style={{
            width: '100%',
            padding: '12px',
            background: loading || !hasData
              ? 'var(--border)' 
              : 'linear-gradient(135deg, #aa3bff, #7c3aed)',
            color: 'white',
            border: 'none',
            borderRadius: 'var(--radius-md)',
            cursor: loading || !hasData ? 'not-allowed' : 'pointer',
            fontSize: '16px',
            fontWeight: 600,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            gap: '8px',
            transition: 'all 0.2s',
            opacity: loading || !hasData ? 0.6 : 1
          }}
        >
          {loading ? (
            <>
              <span className="spinner-small"></span>
              Forecasting...
            </>
          ) : (
            <>
              <FaPlay size={14} /> Run Forecast
            </>
          )}
        </button>

        {!hasData && (
          <div style={{ fontSize: '12px', color: 'var(--warning)', textAlign: 'center' }}>
            ⚠️ Please upload data first
          </div>
        )}
      </div>
    </div>
  );
}

export default ForecastControls;