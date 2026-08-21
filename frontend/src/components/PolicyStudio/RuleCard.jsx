import React, { useState } from 'react';
import { SeverityBadge } from '../shared/SeverityBadge';
import { StatusBadge } from '../shared/StatusBadge';
import { ChevronDown, ChevronUp, Check, X, ShieldAlert, FileText, Info } from 'lucide-react';

export function RuleCard({ rule, onStatusChange }) {
  const [expanded, setExpanded] = useState(false);
  const isApproved = rule.status === 'approved';
  const isRejected = rule.status === 'rejected';
  const isDraft = rule.status === 'draft';

  const isLowConfidence = rule.extraction_confidence < 0.85;

  return (
    <div
      className="glass-card"
      style={{
        padding: '18px 20px',
        marginBottom: '14px',
        borderColor: isApproved
          ? 'rgba(16, 185, 129, 0.25)'
          : isRejected
          ? 'rgba(239, 68, 68, 0.2)'
          : 'var(--border-color)',
        background: isApproved
          ? 'rgba(16, 185, 129, 0.03)'
          : 'var(--bg-card)',
      }}
    >
      {/* Top Header */}
      <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: '16px' }}>
        <div style={{ flex: 1 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '8px', flexWrap: 'wrap' }}>
            <span style={{
              fontSize: '0.75rem',
              fontWeight: 700,
              padding: '3px 8px',
              borderRadius: '4px',
              background: 'rgba(255, 255, 255, 0.06)',
              color: 'var(--text-muted)',
              fontFamily: 'var(--font-mono)',
            }}>
              {rule.target_asset_type}
            </span>

            <SeverityBadge severity={rule.severity} />
            <StatusBadge status={rule.status} />

            {isLowConfidence && (
              <span style={{
                fontSize: '0.72rem',
                fontWeight: 600,
                color: '#F59E0B',
                background: 'rgba(245, 158, 11, 0.15)',
                padding: '2px 8px',
                borderRadius: '4px',
                display: 'inline-flex',
                alignItems: 'center',
                gap: '4px'
              }}>
                <ShieldAlert size={12} />
                Low Confidence Review
              </span>
            )}
          </div>

          <h4 style={{ fontSize: '1.02rem', fontWeight: 600, color: 'var(--text-main)', lineHeight: 1.4 }}>
            {rule.description}
          </h4>

          <div style={{ display: 'flex', alignItems: 'center', gap: '14px', marginTop: '6px', fontSize: '0.82rem', color: 'var(--text-muted)' }}>
            <span>Metric: <code className="mono" style={{ color: '#A5B4FC', background: 'rgba(99, 102, 241, 0.12)', padding: '2px 6px', borderRadius: '4px' }}>{rule.metric_path}</code></span>
            <span>Target: <code className="mono" style={{ color: '#34D399', background: 'rgba(16, 185, 129, 0.12)', padding: '2px 6px', borderRadius: '4px' }}>{rule.operator} {String(rule.threshold)}</code></span>
            <span>Confidence: <strong style={{ color: isLowConfidence ? '#F59E0B' : '#9CA3AF' }}>{Math.round(rule.extraction_confidence * 100)}%</strong></span>
          </div>
        </div>

        {/* Action Controls */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <button
            onClick={() => onStatusChange(rule.id, 'approved')}
            className="btn btn-sm btn-success"
            style={{
              opacity: isApproved ? 1 : 0.8,
              boxShadow: isApproved ? '0 0 12px rgba(16, 185, 129, 0.3)' : 'none',
            }}
          >
            <Check size={14} />
            {isApproved ? 'Approved' : 'Approve'}
          </button>

          <button
            onClick={() => onStatusChange(rule.id, 'rejected')}
            className="btn btn-sm btn-danger"
            style={{
              opacity: isRejected ? 1 : 0.8,
            }}
          >
            <X size={14} />
            {isRejected ? 'Rejected' : 'Reject'}
          </button>

          <button
            onClick={() => setExpanded(!expanded)}
            style={{
              background: 'transparent',
              border: 'none',
              color: 'var(--text-muted)',
              cursor: 'pointer',
              padding: '6px',
              borderRadius: '6px',
              display: 'flex',
              alignItems: 'center',
            }}
          >
            {expanded ? <ChevronUp size={18} /> : <ChevronDown size={18} />}
          </button>
        </div>
      </div>

      {/* Expanded Provenance Details */}
      {expanded && (
        <div style={{
          marginTop: '16px',
          paddingTop: '14px',
          borderTop: '1px solid rgba(255, 255, 255, 0.06)',
          display: 'grid',
          gap: '10px',
          fontSize: '0.85rem',
        }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', color: 'var(--text-muted)', marginBottom: '4px', fontWeight: 600, fontSize: '0.78rem' }}>
              <FileText size={14} />
              VERBATIM ORIGINAL CLAUSE FROM PDF (AUDIT PROVENANCE)
            </div>
            <p style={{
              background: 'rgba(0, 0, 0, 0.3)',
              padding: '10px 14px',
              borderRadius: 'var(--radius-sm)',
              color: '#E2E8F0',
              fontStyle: 'italic',
              borderLeft: '3px solid var(--primary)',
            }}>
              "{rule.clause_text}"
            </p>
          </div>

          {rule.extraction_notes && (
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px', color: 'var(--text-muted)', marginBottom: '4px', fontWeight: 600, fontSize: '0.78rem' }}>
                <Info size={14} />
                LLM EXTRACTION NOTES & ASSUMPTIONS
              </div>
              <p style={{
                background: 'rgba(0, 0, 0, 0.2)',
                padding: '8px 12px',
                borderRadius: 'var(--radius-sm)',
                color: 'var(--text-muted)',
              }}>
                {rule.extraction_notes}
              </p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
