import React, { useState, useRef } from 'react';
import { UploadCloud, FileText, Loader2, Sparkles } from 'lucide-react';

export function UploadZone({ onUpload, isUploading }) {
  const [isDragOver, setIsDragOver] = useState(false);
  const fileInputRef = useRef(null);

  const handleDragOver = (e) => {
    e.preventDefault();
    setIsDragOver(true);
  };

  const handleDragLeave = () => {
    setIsDragOver(false);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragOver(false);
    const files = e.dataTransfer.files;
    if (files && files.length > 0) {
      if (files[0].name.toLowerCase().endsWith('.pdf')) {
        onUpload(files[0]);
      } else {
        alert('Please upload a valid .pdf file.');
      }
    }
  };

  const handleFileChange = (e) => {
    const files = e.target.files;
    if (files && files.length > 0) {
      onUpload(files[0]);
    }
  };

  return (
    <div
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
      onDrop={handleDrop}
      onClick={() => !isUploading && fileInputRef.current.click()}
      style={{
        padding: '36px 24px',
        textAlign: 'center',
        border: `2px dashed ${isDragOver ? 'var(--primary)' : 'var(--border-color)'}`,
        background: isDragOver ? 'rgba(99, 102, 241, 0.08)' : 'rgba(255, 255, 255, 0.02)',
        borderRadius: 'var(--radius-lg)',
        cursor: isUploading ? 'not-allowed' : 'pointer',
        transition: 'all 0.25s ease',
        position: 'relative',
        overflow: 'hidden',
      }}
    >
      <input
        type="file"
        ref={fileInputRef}
        onChange={handleFileChange}
        accept=".pdf"
        style={{ display: 'none' }}
      />

      <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '12px' }}>
        <div style={{
          width: '56px',
          height: '56px',
          borderRadius: '16px',
          background: 'rgba(99, 102, 241, 0.15)',
          color: 'var(--primary)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
        }}>
          {isUploading ? (
            <Loader2 size={28} className="animate-spin" style={{ animation: 'spin 1s linear infinite' }} />
          ) : (
            <UploadCloud size={28} />
          )}
        </div>

        <div>
          <h3 style={{ fontSize: '1.05rem', fontWeight: 600, color: 'var(--text-main)', marginBottom: '4px' }}>
            {isUploading ? 'Extracting Compliance Rules with LLM...' : 'Upload Enterprise Policy PDF'}
          </h3>
          <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
            Drag and drop your policy manual (.pdf) or click to browse (Max 10MB)
          </p>
        </div>

        {!isUploading && (
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginTop: '4px' }}>
            <span style={{ fontSize: '0.75rem', color: 'var(--text-dim)', background: 'rgba(255, 255, 255, 0.04)', padding: '4px 10px', borderRadius: '4px' }}>
              ⚡ Full-Document LLM Extraction
            </span>
            <span style={{ fontSize: '0.75rem', color: 'var(--text-dim)', background: 'rgba(255, 255, 255, 0.04)', padding: '4px 10px', borderRadius: '4px' }}>
              🔒 Human Review Gated
            </span>
          </div>
        )}
      </div>

      <style>{`
        @keyframes spin {
          from { transform: rotate(0deg); }
          to { transform: rotate(360deg); }
        }
      `}</style>
    </div>
  );
}
