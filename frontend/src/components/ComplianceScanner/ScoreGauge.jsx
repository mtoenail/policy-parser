import React from 'react';
import { CheckCircle2, XCircle, SkipForward, AlertOctagon } from 'lucide-react';

export function ScoreGauge({ score, passed, failed, skipped, errors, totalChecks }) {
  // Score color logic
  let scoreColor = '#10B981'; // Green >= 80%
  let scoreLabel = 'COMPLIANT';
  if (score === null || score === undefined) {
    scoreColor = '#64748B';
    scoreLabel = 'NO DATA';
  } else if (score < 60) {
    scoreColor = '#EF4444'; // Red < 60%
    scoreLabel = 'NON-COMPLIANT';
  } else if (score < 80) {
    scoreColor = '#F59E0B'; // Amber 60-79%
    scoreLabel = 'AT RISK';
  }

  const displayScore = score !== null && score !== undefined ? `${score}%` : 'N/A';

  return (
    <div
      className="glass-card"
      style={{
        padding: '24px',
        marginBottom: '24px',
        background: `linear-gradient(135deg, rgba(17, 24, 39, 0.95) 0%, rgba(15, 23, 42, 0.95) 100%)`,
        border: `1px solid rgba(255, 255, 255, 0.1)`,
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '20px' }}>
        {/* Left: Big Score display */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '20px' }}>
          <div style={{
            width: '96px',
            height: '96px',
            borderRadius: '50%',
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            justifyContent: 'center',
            border: `4px solid ${scoreColor}`,
            boxShadow: `0 0 25px ${scoreColor}40`,
            background: 'rgba(0, 0, 0, 0.3)',
          }}>
            <span style={{ fontSize: '1.5rem', fontWeight: 800, color: scoreColor }}>
              {displayScore}
            </span>
          </div>

          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
              <span style={{
                fontSize: '0.75rem',
                fontWeight: 700,
                padding: '2px 8px',
                borderRadius: '4px',
                background: `${scoreColor}25`,
                color: scoreColor,
                border: `1px solid ${scoreColor}40`,
              }}>
                {scoreLabel}
              </span>
              <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                Severity-Weighted Formula
              </span>
            </div>
            <h3 style={{ fontSize: '1.25rem', fontWeight: 700, color: '#fff' }}>
              Compliance Scan Result
            </h3>
            <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>
              Evaluated against approved deterministic compliance rules.
            </p>
          </div>
        </div>

        {/* Right: Counter Pills */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px', flexWrap: 'wrap' }}>
          <div style={{
            padding: '12px 18px',
            borderRadius: 'var(--radius-md)',
            background: 'var(--pass-bg)',
            border: '1px solid var(--pass-border)',
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
          }}>
            <CheckCircle2 size={18} color="var(--pass)" />
            <div>
              <div style={{ fontSize: '1.1rem', fontWeight: 800, color: 'var(--pass)' }}>{passed}</div>
              <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', fontWeight: 600 }}>PASSED</div>
            </div>
          </div>

          <div style={{
            padding: '12px 18px',
            borderRadius: 'var(--radius-md)',
            background: 'var(--fail-bg)',
            border: '1px solid var(--fail-border)',
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
          }}>
            <XCircle size={18} color="var(--fail)" />
            <div>
              <div style={{ fontSize: '1.1rem', fontWeight: 800, color: 'var(--fail)' }}>{failed}</div>
              <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', fontWeight: 600 }}>FAILED</div>
            </div>
          </div>

          <div style={{
            padding: '12px 18px',
            borderRadius: 'var(--radius-md)',
            background: 'var(--skip-bg)',
            border: '1px solid var(--skip-border)',
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
          }}>
            <SkipForward size={18} color="var(--skip)" />
            <div>
              <div style={{ fontSize: '1.1rem', fontWeight: 800, color: 'var(--skip)' }}>{skipped}</div>
              <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', fontWeight: 600 }}>SKIPPED</div>
            </div>
          </div>

          <div style={{
            padding: '12px 18px',
            borderRadius: 'var(--radius-md)',
            background: 'var(--error-bg)',
            border: '1px solid var(--error-border)',
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
          }}>
            <AlertOctagon size={18} color="var(--error)" />
            <div>
              <div style={{ fontSize: '1.1rem', fontWeight: 800, color: 'var(--error)' }}>{errors}</div>
              <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', fontWeight: 600 }}>ERRORS</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
