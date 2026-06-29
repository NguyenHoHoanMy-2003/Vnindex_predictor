import React from 'react';
import { FaChartLine, FaMicrochip, FaHistory } from 'react-icons/fa';

function Dashboard({ models, history, forecastResult }) {
  const totalPredictions = history ? history.length : 0;
  const modelsAvailable = models ? models.length : 0;
  const lastPrediction = history && history.length > 0 ? history[history.length - 1] : null;

  return (
    <div className="card">
      <h2 className="card-title">
        <FaChartLine /> Dashboard
      </h2>
      
      <div className="dashboard-stats">
        <div className="stat-box">
          <div className="number">{totalPredictions}</div>
          <div className="label">Predictions</div>
        </div>
        <div className="stat-box green">
          <div className="number">{modelsAvailable}</div>
          <div className="label">Models</div>
        </div>
      </div>

      <div className="models-list">
        <h3><FaMicrochip /> Models</h3>
        {models && models.length > 0 ? (
          models.map(model => (
            <div key={model.id} className="model-item">
              <span className="name">{model.name}</span>
              <span className="badge">Ready</span>
            </div>
          ))
        ) : (
          <div style={{ fontSize: '14px', color: 'var(--text)', opacity: 0.6 }}>
            No models loaded
          </div>
        )}
      </div>

      {lastPrediction && (
        <div style={{ borderTop: '1px solid var(--border)', paddingTop: '12px', marginTop: '4px' }}>
          <h3 style={{ fontSize: '14px', fontWeight: 600, color: 'var(--text-h)', marginBottom: '8px' }}>
            <FaHistory /> Last Prediction
          </h3>
          <div style={{ fontSize: '14px', color: 'var(--text)' }}>
            <div>Date: {lastPrediction.forecast_date}</div>
            <div>Value: {lastPrediction.predicted_value?.toFixed(2)}</div>
            <div style={{ fontSize: '12px', opacity: 0.6 }}>{lastPrediction.model_type}</div>
          </div>
        </div>
      )}
    </div>
  );
}

export default Dashboard;