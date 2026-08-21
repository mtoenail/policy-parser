import React from 'react';
import { AlertCircle, CheckCircle2, ArrowRight, ShieldCheck } from 'lucide-react';

export function ApprovalBanner({ rules, onGoToScanner }) {
  const total = rules.length;
  if (total === 0) return null;

  const approvedCount = rules.filter(r => r.status === 'approved').length;
  const rejectedCount = rules.filter(r => r.status === 'rejected').length;
  const draftCount = rules.filter(r => r.status === 'draft').length;
  const allApproved = approvedCount === total;
  const percentage = Math.round((approvedCount / total) * 100);

  return (
    <div
      className="glass-card"
      style={{
        padding: '18px 24px',
        marginBottom: '24px',
        background: allApproved
          ? 'linear-gradient(135deg, rgba(16, 185, 129, 0.12) 0%, rgba(6, 182, 212, 0.08) 100%)'
          : 'rgba(245, 158, 11, 0.08)',
        borderColor: allApproved
          ? 'rgba(16, 185, 129, 0.4)'
          : 'rgba(245, 158, 11, 0.3)',
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '16px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
          <div style={{
            width: '40px',
            height: '40px',
            borderRadius: '10px',
            background: allApproved ? 'rgba(16, 185, 129, 0.2)' : 'rgba(245, 158, 11, 0.2)',
            color: allApproved ? 'var(--pass)' : 'var(--error)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}>
            {allApproved ? <ShieldCheck size={24} /> : <AlertCircle size={24} />}
          </div>

          <div>
            <h4 style={{ fontSize: '1rem', fontWeight: 700, color: 'var(--text-main)' }}>
              {allApproved
                ? 'All Rules Verified & Approved!'
                : `${draftCount + rejectedCount} of ${total} rules require approval`}
            </h4>
            <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>
              {allApproved
                ? 'Your policy is verified. You can now execute deterministic compliance scans.'
                : 'Enterprise compliance requires human verification on extracted rules before scanning telemetry.'}
            </p>
          </div>
        </div>

        <div>
          {allApproved ? (
            <button
              onClick={onGoToScanner}
              className="btn btn-primary"
              style={{
                background: 'linear-gradient(135deg, #10B981 0%, #059669 100%)',
                boxShadow: '0 0 20px rgba(16, 185, 129, 0.4)',
              }}
            >
              <span>Go to Compliance Scanner</span>
              <ArrowRight size={16} />
            </button>
          ) : (
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
              <div style={{
                width: '120px',
                height: '8px',
                background: 'rgba(255, 255, 255, 0.1)',
                borderRadius: '4px',
                overflow: 'hidden',
              }}>
                <div style={{
                  width: `${percentage}%`,
                  height: '100%',
                  background: 'linear-gradient(to right, #F59E0B, #10B981)',
                  transition: 'width 0.3s ease',
                }} />
              </div>
              <span className="mono" style={{ fontSize: '0.82rem', fontWeight: 600, color: 'var(--text-muted)' }}>
                {percentage}%
              </span>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
