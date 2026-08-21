import React from 'react';
import { History, Download, Eye, Clock } from 'lucide-react';

export function ScanHistory({ scans, selectedScanId, onSelectScan, currentScanData }) {
  const handleExportJson = () => {
    if (!currentScanData) return;
    const dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(currentScanData, null, 2));
    const downloadAnchor = document.createElement('a');
    downloadAnchor.setAttribute("href", dataStr);
    downloadAnchor.setAttribute("download", `compliance_scan_${currentScanData.id || 'export'}.json`);
    document.body.appendChild(downloadAnchor);
    downloadAnchor.click();
    downloadAnchor.remove();
  };

  return (
    <div className="glass-card" style={{ padding: '22px', marginTop: '28px' }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '16px' }}>
        <h3 style={{ fontSize: '1.05rem', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '8px' }}>
          <History size={18} color="var(--primary)" />
          Historical Audit Trail & Scan History
        </h3>

        {currentScanData && (
          <button
            onClick={handleExportJson}
            className="btn btn-secondary btn-sm"
            style={{ gap: '6px' }}
          >
            <Download size={14} />
            Export JSON Audit Report
          </button>
        )}
      </div>

      {scans.length === 0 ? (
        <p style={{ fontSize: '0.85rem', color: 'var(--text-dim)', fontStyle: 'italic', textAlign: 'center', padding: '20px 0' }}>
          No scans recorded yet. Run your first compliance scan above.
        </p>
      ) : (
        <div style={{ overflowX: 'auto' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.84rem' }}>
            <thead>
              <tr style={{ borderBottom: '1px solid rgba(255, 255, 255, 0.08)', color: 'var(--text-muted)', textAlign: 'left' }}>
                <th style={{ padding: '10px 12px' }}>Scan ID</th>
                <th style={{ padding: '10px 12px' }}>Compliance Score</th>
                <th style={{ padding: '10px 12px' }}>Verdicts</th>
                <th style={{ padding: '10px 12px' }}>Executed At</th>
                <th style={{ padding: '10px 12px', textAlign: 'right' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {scans.map(s => {
                const isSelected = s.id === selectedScanId;
                const scoreDisplay = s.compliance_score !== null && s.compliance_score !== undefined ? `${s.compliance_score}%` : 'N/A';
                const scoreColor = s.compliance_score >= 80 ? 'var(--pass)' : s.compliance_score >= 60 ? 'var(--error)' : 'var(--fail)';

                return (
                  <tr
                    key={s.id}
                    style={{
                      borderBottom: '1px solid rgba(255, 255, 255, 0.04)',
                      background: isSelected ? 'rgba(99, 102, 241, 0.08)' : 'transparent',
                      transition: 'background 0.2s',
                    }}
                  >
                    <td className="mono" style={{ padding: '12px', color: 'var(--text-main)' }}>
                      {s.id.substring(0, 8)}...
                    </td>
                    <td style={{ padding: '12px' }}>
                      <strong style={{ color: scoreColor }}>{scoreDisplay}</strong>
                    </td>
                    <td style={{ padding: '12px' }}>
                      <span style={{ color: 'var(--pass)' }}>{s.passed} Pass</span> •{' '}
                      <span style={{ color: 'var(--fail)' }}>{s.failed} Fail</span>
                      {s.skipped > 0 && <span> • <span style={{ color: 'var(--skip)' }}>{s.skipped} Skip</span></span>}
                    </td>
                    <td style={{ padding: '12px', color: 'var(--text-muted)' }}>
                      {s.executed_at ? new Date(s.executed_at).toLocaleString() : 'Just now'}
                    </td>
                    <td style={{ padding: '12px', textAlign: 'right' }}>
                      <button
                        onClick={() => onSelectScan(s.id)}
                        className="btn btn-secondary btn-sm"
                        style={{ padding: '4px 10px' }}
                      >
                        <Eye size={13} />
                        View
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
