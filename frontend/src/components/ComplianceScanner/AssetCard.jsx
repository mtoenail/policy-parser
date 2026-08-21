import React from 'react';
import { StatusBadge } from '../shared/StatusBadge';
import { Server, CheckCircle2, XCircle, SkipForward, AlertOctagon } from 'lucide-react';

export function AssetCard({ assetId, results }) {
  const passedCount = results.filter(r => r.status === 'pass').length;
  const failedCount = results.filter(r => r.status === 'fail').length;
  const skippedCount = results.filter(r => r.status === 'skip').length;
  const errorCount = results.filter(r => r.status === 'error').length;

  const isAllPass = failedCount === 0 && errorCount === 0;

  return (
    <div
      className="glass-card"
      style={{
        padding: '20px',
        marginBottom: '16px',
        borderColor: !isAllPass ? 'rgba(239, 68, 68, 0.25)' : 'rgba(16, 185, 129, 0.2)',
      }}
    >
      {/* Asset Header */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '16px', borderBottom: '1px solid rgba(255, 255, 255, 0.06)', paddingBottom: '12px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <div style={{
            width: '32px',
            height: '32px',
            borderRadius: '8px',
            background: 'rgba(255, 255, 255, 0.05)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            color: 'var(--primary)',
          }}>
            <Server size={18} />
          </div>
          <div>
            <h4 style={{ fontSize: '1rem', fontWeight: 700, color: '#fff' }}>
              {assetId}
            </h4>
            <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
              Infrastructure Asset Telemetry Check
            </span>
          </div>
        </div>

        {/* Mini status pills */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
          {passedCount > 0 && <span className="badge badge-pass">{passedCount} Pass</span>}
          {failedCount > 0 && <span className="badge badge-fail">{failedCount} Fail</span>}
          {skippedCount > 0 && <span className="badge badge-skip">{skippedCount} Skip</span>}
          {errorCount > 0 && <span className="badge badge-error">{errorCount} Error</span>}
        </div>
      </div>

      {/* Results checks list */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
        {results.map((res, idx) => {
          const actualDisplay = res.actual_value !== null && res.actual_value !== undefined
            ? (typeof res.actual_value === 'object' ? JSON.stringify(res.actual_value) : String(res.actual_value))
            : 'None (Absent)';

          return (
            <div
              key={idx}
              style={{
                padding: '12px 14px',
                borderRadius: 'var(--radius-sm)',
                background: 'rgba(0, 0, 0, 0.3)',
                border: `1px solid ${
                  res.status === 'fail'
                    ? 'rgba(239, 68, 68, 0.2)'
                    : res.status === 'pass'
                    ? 'rgba(16, 185, 129, 0.15)'
                    : 'rgba(255, 255, 255, 0.05)'
                }`,
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '6px', flexWrap: 'wrap', gap: '8px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
                  <span className="mono" style={{ fontSize: '0.85rem', fontWeight: 600, color: '#E2E8F0' }}>
                    {res.metric_path_used || 'rule'}
                  </span>
                  <span style={{ fontSize: '0.75rem', color: 'var(--text-dim)' }}>
                    Target: <code className="mono" style={{ color: '#93C5FD' }}>{res.expected}</code>
                  </span>
                  <span style={{ fontSize: '0.75rem', color: 'var(--text-dim)' }}>
                    Observed: <code className="mono" style={{ color: res.status === 'fail' ? '#FCA5A5' : res.status === 'pass' ? '#86EFAC' : '#CBD5E1' }}>{actualDisplay}</code>
                  </span>
                </div>
                <StatusBadge status={res.status} />
              </div>

              {/* Audit Reason */}
              <p style={{
                fontSize: '0.82rem',
                color: res.status === 'fail' ? '#FCA5A5' : res.status === 'pass' ? '#A7F3D0' : '#CBD5E1',
                lineHeight: 1.4,
              }}>
                {res.audit_reason}
              </p>
            </div>
          );
        })}
      </div>
    </div>
  );
}
