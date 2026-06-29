import React, { useState } from 'react';
import { FaTable, FaSort, FaSortUp, FaSortDown } from 'react-icons/fa';

function DataTable({ data }) {
  const [sortField, setSortField] = useState(null);
  const [sortDirection, setSortDirection] = useState('asc');

  if (!data || data.length === 0) {
    return (
      <div className="card">
        <h2 className="card-title">
          <FaTable /> Uploaded Data
        </h2>
        <div className="empty-state">
          No data uploaded yet. Please upload a CSV file.
        </div>
      </div>
    );
  }

  // Lấy tất cả columns từ dữ liệu
  const columns = Object.keys(data[0]);
  
  // Format lại tên cột
  const columnLabels = {
    'Date': '📅 Date',
    'Close': '💰 Close',
    'Open': '📊 Open',
    'High': '📈 High',
    'Low': '📉 Low',
    'Volume': '📦 Volume',
    'Change_Percent': '🔄 Change %'
  };

  // Hàm sort
  const handleSort = (field) => {
    if (sortField === field) {
      setSortDirection(sortDirection === 'asc' ? 'desc' : 'asc');
    } else {
      setSortField(field);
      setSortDirection('asc');
    }
  };

  // Sort data
  const sortedData = [...data];
  if (sortField) {
    sortedData.sort((a, b) => {
      let aVal = a[sortField];
      let bVal = b[sortField];
      
      if (typeof aVal === 'string') {
        aVal = aVal.toLowerCase();
        bVal = bVal.toLowerCase();
      }
      
      if (aVal < bVal) return sortDirection === 'asc' ? -1 : 1;
      if (aVal > bVal) return sortDirection === 'asc' ? 1 : -1;
      return 0;
    });
  }

  // Lấy 15 dòng đầu tiên
  const displayData = sortedData.slice(0, 15);

  const getSortIcon = (field) => {
    if (sortField !== field) {
      return <FaSort style={{ display: 'inline', opacity: 0.3 }} />;
    }
    return sortDirection === 'asc' ? 
      <FaSortUp style={{ display: 'inline' }} /> : 
      <FaSortDown style={{ display: 'inline' }} />;
  };

  // Format giá trị
  const formatValue = (value, column) => {
    if (value === null || value === undefined) return '-';
    
    if (column === 'Change_Percent' || column === '% Thay đổi (TV)') {
      const num = parseFloat(value);
      if (isNaN(num)) return value;
      const isPositive = num >= 0;
      return (
        <span style={{ 
          color: isPositive ? '#10b981' : '#ef4444',
          fontWeight: 600,
          display: 'flex',
          alignItems: 'center',
          gap: '4px'
        }}>
          {isPositive ? '▲' : '▼'} {num.toFixed(2)}%
        </span>
      );
    }
    
    if (column === 'Volume' || column === 'KL') {
      const num = parseFloat(value);
      if (isNaN(num)) return value;
      if (num >= 1e9) return (num / 1e9).toFixed(2) + 'B';
      if (num >= 1e6) return (num / 1e6).toFixed(2) + 'M';
      if (num >= 1e3) return (num / 1e3).toFixed(2) + 'K';
      return num.toString();
    }
    
    if (typeof value === 'number') {
      return value.toFixed(2);
    }
    
    return value;
  };

  return (
    <div className="card">
      <h2 className="card-title">
        <FaTable /> Uploaded Data
        <span style={{ fontSize: '14px', fontWeight: 'normal', opacity: 0.6, marginLeft: '8px' }}>
          ({data.length} rows, showing 15)
        </span>
      </h2>

      <div className="table-wrapper">
        <table className="history-table">
          <thead>
            <tr>
              {columns.map(col => (
                <th 
                  key={col} 
                  onClick={() => handleSort(col)}
                  style={{ cursor: 'pointer' }}
                >
                  {columnLabels[col] || col} {getSortIcon(col)}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {displayData.map((row, index) => (
              <tr key={index}>
                {columns.map(col => (
                  <td key={col}>
                    {formatValue(row[col], col)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
        {data.length > 15 && (
          <div style={{ 
            textAlign: 'center', 
            padding: '12px', 
            color: 'var(--text)', 
            opacity: 0.6,
            fontSize: '14px',
            borderTop: '1px solid var(--border)'
          }}>
            Showing 15 of {data.length} rows
          </div>
        )}
      </div>
    </div>
  );
}

export default DataTable;