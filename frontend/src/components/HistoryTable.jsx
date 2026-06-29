import React, { useState } from 'react';
import { FaHistory, FaSort, FaSortUp, FaSortDown } from 'react-icons/fa';

function HistoryTable({ history }) {
  const [sortField, setSortField] = useState('timestamp');
  const [sortDirection, setSortDirection] = useState('desc');

  if (!history || history.length === 0) {
    return (
      <div className="card">
        <h2 className="card-title">
          <FaHistory /> Forecast History
        </h2>
        <div className="empty-state">
          No forecasts yet. Run a forecast to see results here.
        </div>
      </div>
    );
  }

  const handleSort = (field) => {
    if (sortField === field) {
      setSortDirection(sortDirection === 'asc' ? 'desc' : 'asc');
    } else {
      setSortField(field);
      setSortDirection('asc');
    }
  };

  const sortedHistory = [...history].sort((a, b) => {
    let aVal = a[sortField];
    let bVal = b[sortField];
    
    if (sortField === 'predicted_value' || sortField === 'confidence' || sortField === 'change_percent' || sortField === 'actual_value') {
      aVal = aVal || 0;
      bVal = bVal || 0;
    }
    
    if (typeof aVal === 'string' && typeof bVal === 'string') {
      return sortDirection === 'asc' ? aVal.localeCompare(bVal) : bVal.localeCompare(aVal);
    }
    
    if (aVal < bVal) return sortDirection === 'asc' ? -1 : 1;
    if (aVal > bVal) return sortDirection === 'asc' ? 1 : -1;
    return 0;
  });

  const getSortIcon = (field) => {
    if (sortField !== field) {
      return <FaSort style={{ display: 'inline', opacity: 0.3 }} />;
    }
    return sortDirection === 'asc' ? <FaSortUp style={{ display: 'inline' }} /> : <FaSortDown style={{ display: 'inline' }} />;
  };

  return (
    <div className="card">
      <h2 className="card-title">
        <FaHistory /> Forecast History
        <span style={{ fontSize: '14px', fontWeight: 'normal', opacity: 0.6, marginLeft: '8px' }}>
          ({history.length} records)
        </span>
      </h2>

      <div className="table-wrapper">
        <table className="history-table">
          <thead>
            <tr>
              <th onClick={() => handleSort('timestamp')}>
                Time {getSortIcon('timestamp')}
              </th>
              <th onClick={() => handleSort('forecast_date')}>
                Date {getSortIcon('forecast_date')}
              </th>
              <th onClick={() => handleSort('model_type')}>
                Model {getSortIcon('model_type')}
              </th>
              <th style={{ textAlign: 'right' }} onClick={() => handleSort('predicted_value')}>
                Predicted {getSortIcon('predicted_value')}
              </th>
              <th style={{ textAlign: 'right' }} onClick={() => handleSort('actual_value')}>
                Actual {getSortIcon('actual_value')}
              </th>
              <th style={{ textAlign: 'right' }} onClick={() => handleSort('change_percent')}>
                Change {getSortIcon('change_percent')}
              </th>
              <th style={{ textAlign: 'right' }} onClick={() => handleSort('confidence')}>
                Conf. {getSortIcon('confidence')}
              </th>
              <th style={{ textAlign: 'center' }}>Direction</th>
            </tr>
          </thead>
          <tbody>
            {sortedHistory.map((entry, index) => (
              <tr key={index}>
                <td className="date-cell">
                  {new Date(entry.timestamp).toLocaleString()}
                </td>
                <td className="forecast-date">
                  {entry.forecast_date}
                  {entry.is_historical && (
                    <span style={{ 
                      fontSize: '10px', 
                      color: '#f59e0b', 
                      marginLeft: '4px',
                      display: 'inline-block'
                    }}>
                      📌
                    </span>
                  )}
                </td>
                <td>
                  <span className="badge-model">{entry.model_type}</span>
                </td>
                <td className="predicted-value" style={{ textAlign: 'right' }}>
                  {entry.predicted_value?.toFixed(2)}
                </td>
                <td style={{ textAlign: 'right' }}>
                  {entry.actual_value !== null && entry.actual_value !== undefined
                    ? <span style={{ fontWeight: 500 }}>{entry.actual_value.toFixed(2)}</span>
                    : <span style={{ color: 'var(--text)', opacity: 0.4 }}>—</span>
                  }
                </td>
                <td style={{ textAlign: 'right' }}>
                  <span style={{
                    color: entry.change_percent >= 0 ? '#10b981' : '#ef4444',
                    fontWeight: 600,
                    fontSize: '13px'
                  }}>
                    {entry.change_percent !== null && entry.change_percent !== undefined
                      ? `${entry.change_percent >= 0 ? '▲' : '▼'} ${entry.change_percent.toFixed(2)}%`
                      : 'N/A'}
                  </span>
                </td>
                <td style={{ textAlign: 'right' }}>
                  <span className="confidence-value">{entry.confidence?.toFixed(1)}%</span>
                </td>
                <td style={{ textAlign: 'center' }}>
                  {entry.direction === 'up' && <span className="direction-up">▲</span>}
                  {entry.direction === 'down' && <span className="direction-down">▼</span>}
                  {!entry.direction && <span className="direction-neutral">-</span>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export default HistoryTable;