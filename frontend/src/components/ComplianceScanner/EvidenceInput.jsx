import React, { useState } from 'react';
import { Play, Sparkles, AlertCircle, FileCode, CheckCircle2 } from 'lucide-react';

export function EvidenceInput({
  policies,
  selectedPolicyId,
  setSelectedPolicyId,
  evidenceText,
  setEvidenceText,
  onRunScan,
  isRunning,
}) {
  const [jsonError, setJsonError] = useState(null);

  const selectedPolicy = policies.find(p => p.id === selectedPolicyId);
  const isApproved = selectedPolicy && selectedPolicy.total_rules > 0 && selectedPolicy.approved_rules === selectedPolicy.total_rules;

  const validateJson = (text) => {
    setEvidenceText(text);
    if (!text.trim()) {
      setJsonError(null);
      return;
    }
    try {
      JSON.parse(text);
      setJsonError(null);
    } catch (e) {
      setJsonError(e.message);
    }
  };

  const loadSample = async (filename) => {
    try {
      const res = await fetch(`/sample_evidence/${filename}`);
      const data = await res.json();
      setEvidenceText(JSON.stringify(data, null, 2));
      setJsonError(null);
    } catch (err) {
      console.error('Failed to load sample evidence:', err);
    }
  };

  const isButtonDisabled = isRunning || !selectedPolicyId || !isApproved || !evidenceText.trim() || !!jsonError;

  return (
    <div className="glass-card" style={{ padding: '22px' }}>
      <h3 style={{ fontSize: '1.05rem', fontWeight: 700, marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
        <FileCode size={18} color="var(--primary)" />
        Scan Configuration & Evidence
      </h3>

      {/* 1. Policy Dropdown */}
      <div style={{ marginBottom: '16px' }}>
        <label style={{ display: 'block', fontSize: '0.82rem', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '6px' }}>
          Select Approved Policy Document:
        </label>
        <select
          value={selectedPolicyId || ''}
          onChange={(e) => setSelectedPolicyId(e.target.value)}
          style={{
            width: '100%',
            padding: '10px 14px',
            background: 'rgba(0, 0, 0, 0.4)',
            border: `1px solid ${selectedPolicyId && !isApproved ? 'var(--error)' : 'var(--border-color)'}`,
            borderRadius: 'var(--radius-sm)',
            color: '#fff',
            fontSize: '0.88rem',
            fontFamily: 'var(--font-sans)',
            outline: 'none',
          }}
        >
          <option value="" disabled>-- Select a policy --</option>
          {policies.map(p => {
            const appr = p.total_rules > 0 && p.approved_rules === p.total_rules;
            return (
              <option key={p.id} value={p.id}>
                {appr ? '✓' : '⚠️'} {p.title || p.filename} ({p.approved_rules}/{p.total_rules} approved)
              </option>
            );
          })}
        </select>

        {selectedPolicy && !isApproved && (
          <p style={{ fontSize: '0.78rem', color: 'var(--error)', marginTop: '6px', display: 'flex', alignItems: 'center', gap: '4px' }}>
            <AlertCircle size={12} />
            This policy has unapproved rules. Go to Policy Studio to approve all rules before scanning.
          </p>
        )}
      </div>

      {/* 2. Evidence JSON Editor */}
      <div style={{ marginBottom: '16px' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '6px' }}>
          <label style={{ fontSize: '0.82rem', fontWeight: 600, color: 'var(--text-muted)' }}>
            System Telemetry Evidence JSON:
          </label>
          <span style={{ fontSize: '0.75rem', color: jsonError ? 'var(--fail)' : 'var(--pass)' }}>
            {jsonError ? 'Invalid JSON Syntax' : 'Valid JSON ✓'}
          </span>
        </div>

        <textarea
          rows={12}
          value={evidenceText}
          onChange={(e) => validateJson(e.target.value)}
          placeholder='{"assets": [{"asset_id": "prod-db-01", "cpu_utilization": 74.5}]}'
          className="mono"
          style={{
            width: '100%',
            padding: '12px 14px',
            background: 'rgba(0, 0, 0, 0.45)',
            border: `1px solid ${jsonError ? 'var(--fail)' : 'var(--border-color)'}`,
            borderRadius: 'var(--radius-sm)',
            color: '#E2E8F0',
            fontSize: '0.82rem',
            lineHeight: 1.5,
            outline: 'none',
            resize: 'vertical',
          }}
        />

        {jsonError && (
          <p style={{ fontSize: '0.75rem', color: 'var(--fail)', marginTop: '4px' }}>
            {jsonError}
          </p>
        )}
      </div>

      {/* 3. Quick Load Buttons */}
      <div style={{ marginBottom: '20px' }}>
        <span style={{ display: 'block', fontSize: '0.78rem', fontWeight: 600, color: 'var(--text-dim)', marginBottom: '8px' }}>
          Quick-Load Sample Evidence:
        </span>
        <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
          <button
            type="button"
            onClick={() => loadSample('aws_infra_mixed.json')}
            className="btn btn-secondary btn-sm"
          >
            Sample: Mixed (Pass/Fail)
          </button>
          <button
            type="button"
            onClick={() => loadSample('all_passing.json')}
            className="btn btn-secondary btn-sm"
          >
            Sample: 100% Pass
          </button>
          <button
            type="button"
            onClick={() => loadSample('all_failing.json')}
            className="btn btn-secondary btn-sm"
          >
            Sample: Critical Failures
          </button>
        </div>
      </div>

      {/* 4. Run Scan Button */}
      <button
        onClick={onRunScan}
        disabled={isButtonDisabled}
        className="btn btn-primary"
        style={{
          width: '100%',
          padding: '14px',
          fontSize: '1rem',
          fontWeight: 700,
        }}
      >
        <Play size={18} />
        {isRunning ? 'Running Deterministic Engine...' : 'Run Compliance Scan'}
      </button>

      {isButtonDisabled && !isRunning && (
        <p style={{ fontSize: '0.75rem', color: 'var(--text-dim)', textAlign: 'center', marginTop: '8px' }}>
          {!selectedPolicyId
            ? 'Select an approved policy above'
            : !isApproved
            ? 'Policy must be 100% approved before scanning'
            : jsonError
            ? 'Fix JSON syntax error'
            : 'Enter valid evidence JSON'}
        </p>
      )}
    </div>
  );
}
