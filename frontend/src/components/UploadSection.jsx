import React, { useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import { FaUpload, FaFileCsv, FaTrash } from 'react-icons/fa';
import { ThreeDots } from 'react-loader-spinner';

function UploadSection({ onUpload, loading, onClear, hasData, fileName }) {
  const onDrop = useCallback((acceptedFiles) => {
    if (acceptedFiles.length > 0) {
      onUpload(acceptedFiles[0]);
    }
  }, [onUpload]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { 'text/csv': ['.csv'] },
    maxFiles: 1
  });

  return (
    <div className="card">
      <h2 className="card-title">
        <FaUpload /> Upload Data
        {hasData && (
          <span style={{ fontSize: '12px', color: 'var(--success)', marginLeft: '8px' }}>
            ✅ Loaded {fileName ? `(${fileName})` : ''}
          </span>
        )}
      </h2>
      
      <div
        {...getRootProps()}
        className={`dropzone ${isDragActive ? 'active' : ''}`}
        style={{ opacity: hasData ? 0.6 : 1 }}
      >
        <input {...getInputProps()} />
        
        {loading ? (
          <div className="spinner-container">
            <ThreeDots color="#aa3bff" height={40} width={40} />
          </div>
        ) : (
          <>
            <div className="icon"><FaFileCsv /></div>
            <div className="text">
              {hasData ? '✅ Data already loaded. Click to replace.' : 
               isDragActive ? 'Drop CSV file here' : 'Drag & drop CSV file, or click to select'}
            </div>
            <div className="subtext">
              Supported: Date, Close, Open, High, Low, Volume, Change_Percent
            </div>
          </>
        )}
      </div>
      
      <div style={{ display: 'flex', gap: '8px', marginTop: '12px' }}>
        {!loading && (
          <div className="upload-info" style={{ flex: 1 }}>
            <strong>Format:</strong> CSV with headers
            {hasData && fileName && (
              <span style={{ marginLeft: '12px', opacity: 0.6, fontSize: '12px' }}>
                📄 {fileName}
              </span>
            )}
          </div>
        )}
        
        {hasData && onClear && (
          <button
            onClick={onClear}
            style={{
              background: 'var(--danger-bg)',
              color: 'var(--danger)',
              border: '1px solid var(--danger)',
              padding: '4px 12px',
              borderRadius: 'var(--radius-sm)',
              cursor: 'pointer',
              fontSize: '12px',
              display: 'flex',
              alignItems: 'center',
              gap: '4px'
            }}
          >
            <FaTrash size={12} /> Clear
          </button>
        )}
      </div>
    </div>
  );
}

export default UploadSection;