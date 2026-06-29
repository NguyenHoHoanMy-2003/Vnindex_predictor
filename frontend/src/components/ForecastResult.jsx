import React from 'react';
import { FaChartLine, FaExclamationCircle } from 'react-icons/fa';

function ForecastResult({ result }) {
  if (!result) return null;

  const isSuccess = result.success;
  const modelType = result.model_type;
  const resultData = result.result;
  const forecastDate = result.forecast_date;
  const message = result.message || '';

  // Kiểm tra nếu là "both"
  const isBoth = modelType === 'both' && resultData && resultData.ardl_result && resultData.lstm_result;

  // Kiểm tra xem có phải historical không
  const isHistorical = resultData?.is_historical || false;

  return (
    <div className="card">
      <h2 className="card-title">
        <FaChartLine /> Forecast Result
        {isHistorical && (
          <span style={{ 
            fontSize: '12px', 
            color: '#f59e0b', 
            marginLeft: '8px',
            fontWeight: 'normal'
          }}>
            📌 Historical Value
          </span>
        )}
      </h2>
      
      {!isSuccess ? (
        <div className="result-error">
          <FaExclamationCircle />
          {result.error || 'Forecast failed'}
        </div>
      ) : isBoth ? (
        // Hiển thị cả 2 model cho "both"
        <>
          {message && (
            <div style={{
              background: 'var(--warning-bg)',
              color: 'var(--warning)',
              padding: '8px 12px',
              borderRadius: 'var(--radius-sm)',
              fontSize: '13px',
              marginBottom: '12px',
              textAlign: 'center'
            }}>
              {message}
            </div>
          )}
          <div style={{ 
            display: 'grid', 
            gridTemplateColumns: '1fr 1fr', 
            gap: '16px',
            marginBottom: '8px'
          }}>
            {/* ARDL Result */}
            <div style={{
              background: 'var(--code-bg)',
              borderRadius: 'var(--radius-sm)',
              padding: '16px',
              textAlign: 'center'
            }}>
              <div style={{ fontSize: '14px', fontWeight: 600, color: 'var(--text-h)', marginBottom: '8px' }}>
                ARDL
                {resultData.ardl_result?.is_historical && (
                  <span style={{ fontSize: '11px', color: '#f59e0b', marginLeft: '6px' }}>📌</span>
                )}
              </div>
              <div style={{ fontSize: '28px', fontWeight: 700, color: 'var(--text-h)' }}>
                {resultData.ardl_result?.predicted_value?.toFixed(2) || 'N/A'}
              </div>
              <div style={{ fontSize: '13px', color: 'var(--text)', marginTop: '4px' }}>
                For {forecastDate}
              </div>
              <div style={{ 
                marginTop: '8px', 
                fontSize: '14px',
                color: resultData.ardl_result?.change_percent >= 0 ? '#10b981' : '#ef4444',
                fontWeight: 600
              }}>
                {resultData.ardl_result?.change_percent !== null && resultData.ardl_result?.change_percent !== undefined
                  ? `${resultData.ardl_result.change_percent >= 0 ? '▲' : '▼'} ${resultData.ardl_result.change_percent.toFixed(2)}%`
                  : 'N/A'}
              </div>
              <div style={{ fontSize: '12px', color: 'var(--text)', marginTop: '4px' }}>
                Confidence: {resultData.ardl_result?.confidence?.toFixed(1) || 'N/A'}%
              </div>
              {resultData.ardl_result?.actual_value && (
                <div style={{ 
                  fontSize: '12px', 
                  color: 'var(--text)', 
                  marginTop: '4px',
                  borderTop: '1px solid var(--border)',
                  paddingTop: '4px'
                }}>
                  Actual: {resultData.ardl_result.actual_value.toFixed(2)}
                </div>
              )}
            </div>

            {/* LSTM Result */}
            <div style={{
              background: 'var(--accent-bg)',
              borderRadius: 'var(--radius-sm)',
              padding: '16px',
              textAlign: 'center'
            }}>
              <div style={{ fontSize: '14px', fontWeight: 600, color: 'var(--text-h)', marginBottom: '8px' }}>
                LSTM
                {resultData.lstm_result?.is_historical && (
                  <span style={{ fontSize: '11px', color: '#f59e0b', marginLeft: '6px' }}>📌</span>
                )}
              </div>
              <div style={{ fontSize: '28px', fontWeight: 700, color: 'var(--accent)' }}>
                {resultData.lstm_result?.predicted_value?.toFixed(2) || 'N/A'}
              </div>
              <div style={{ fontSize: '13px', color: 'var(--text)', marginTop: '4px' }}>
                For {forecastDate}
              </div>
              <div style={{ 
                marginTop: '8px', 
                fontSize: '14px',
                color: resultData.lstm_result?.change_percent >= 0 ? '#10b981' : '#ef4444',
                fontWeight: 600
              }}>
                {resultData.lstm_result?.change_percent !== null && resultData.lstm_result?.change_percent !== undefined
                  ? `${resultData.lstm_result.change_percent >= 0 ? '▲' : '▼'} ${resultData.lstm_result.change_percent.toFixed(2)}%`
                  : 'N/A'}
              </div>
              <div style={{ fontSize: '12px', color: 'var(--text)', marginTop: '4px' }}>
                Confidence: {resultData.lstm_result?.confidence?.toFixed(1) || 'N/A'}%
              </div>
              {resultData.lstm_result?.actual_value && (
                <div style={{ 
                  fontSize: '12px', 
                  color: 'var(--text)', 
                  marginTop: '4px',
                  borderTop: '1px solid var(--border)',
                  paddingTop: '4px'
                }}>
                  Actual: {resultData.lstm_result.actual_value.toFixed(2)}
                </div>
              )}
            </div>
          </div>
          <div style={{
            textAlign: 'center',
            fontSize: '12px',
            color: 'var(--text)',
            opacity: 0.5,
            marginTop: '4px'
          }}>
            Both models ran successfully
          </div>
        </>
      ) : (
        // Hiển thị 1 model (ARDL hoặc LSTM)
        <>
          {message && (
            <div style={{
              background: 'var(--warning-bg)',
              color: 'var(--warning)',
              padding: '8px 12px',
              borderRadius: 'var(--radius-sm)',
              fontSize: '13px',
              marginBottom: '12px',
              textAlign: 'center'
            }}>
              {message}
            </div>
          )}
          <div className="result-box">
            <div className="label">Predicted VN-INDEX</div>
            <div className="value">{resultData?.predicted_value?.toFixed(2) || 'N/A'}</div>
            <div className="date">For {forecastDate}</div>
            {resultData?.change_percent !== null && resultData?.change_percent !== undefined && (
              <div style={{ 
                marginTop: '8px', 
                fontSize: '14px',
                color: resultData.change_percent >= 0 ? '#10b981' : '#ef4444',
                fontWeight: 600
              }}>
                {resultData.change_percent >= 0 ? '▲' : '▼'} {resultData.change_percent.toFixed(2)}%
              </div>
            )}
          </div>

          <div className="result-grid">
            <div className="result-item confidence">
              <div className="label">Confidence</div>
              <div className="value">{resultData?.confidence?.toFixed(1) || 'N/A'}%</div>
            </div>
            <div className={`result-item ${
              resultData?.change_percent > 0 ? 'direction-up' : 
              resultData?.change_percent < 0 ? 'direction-down' : 'direction-neutral'
            }`}>
              <div className="label">Direction</div>
              <div className="value">
                {resultData?.change_percent > 0 ? '▲ UP' : 
                 resultData?.change_percent < 0 ? '▼ DOWN' : 'N/A'}
              </div>
            </div>
          </div>

          <div className="result-meta">
            <div className="row">
              <span className="label">Model:</span>
              <span className="value">{resultData?.model || 'N/A'}</span>
            </div>
            <div className="row">
              <span className="label">Method:</span>
              <span className="value">{resultData?.method || 'N/A'}</span>
            </div>
            {resultData?.actual_value && (
              <div className="row" style={{ fontSize: '12px' }}>
                <span className="label">Actual Value:</span>
                <span className="value" style={{ fontWeight: 600 }}>
                  {resultData.actual_value.toFixed(2)}
                </span>
              </div>
            )}
            {resultData?.actual_value && (
              <div className="row" style={{ fontSize: '12px', opacity: 0.6 }}>
                <span className="label">Difference:</span>
                <span className="label">{(resultData.predicted_value - resultData.actual_value).toFixed(2)}</span>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}

export default ForecastResult;