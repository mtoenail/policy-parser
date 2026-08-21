import React, { useState, useEffect } from 'react';
import { UploadZone } from './UploadZone';
import { RuleCard } from './RuleCard';
import { ApprovalBanner } from './ApprovalBanner';
import { fetchPolicies, fetchPolicyDetails, uploadPolicyPdf, updateRuleStatus } from '../../api';
import { FileText, CheckCheck, RefreshCw, AlertCircle } from 'lucide-react';

export function PolicyStudio({ onSelectPolicyForScan }) {
  const [policies, setPolicies] = useState([]);
  const [selectedPolicyId, setSelectedPolicyId] = useState(null);
  const [currentPolicy, setCurrentPolicy] = useState(null);
  const [isUploading, setIsUploading] = useState(false);
  const [loadingDetails, setLoadingDetails] = useState(false);
  const [errorMessage, setErrorMessage] = useState(null);

  const loadPoliciesList = async () => {
    try {
      const data = await fetchPolicies();
      setPolicies(data);
      if (data.length > 0 && !selectedPolicyId) {
        setSelectedPolicyId(data[0].id);
      }
    } catch (err) {
      console.error('Failed to load policies:', err);
    }
  };

  useEffect(() => {
    loadPoliciesList();
  }, []);

  useEffect(() => {
    if (selectedPolicyId) {
      loadPolicyDetails(selectedPolicyId);
    }
  }, [selectedPolicyId]);

  const loadPolicyDetails = async (id) => {
    setLoadingDetails(true);
    setErrorMessage(null);
    try {
      const data = await fetchPolicyDetails(id);
      setCurrentPolicy(data);
    } catch (err) {
      setErrorMessage(err.message || 'Failed to load policy rules');
    } finally {
      setLoadingDetails(false);
    }
  };

  const handleUpload = async (file) => {
    setIsUploading(true);
    setErrorMessage(null);
    try {
      const newPolicy = await uploadPolicyPdf(file);
      await loadPoliciesList();
      setSelectedPolicyId(newPolicy.id);
      setCurrentPolicy(newPolicy);
    } catch (err) {
      setErrorMessage(err.message || 'Failed to process and extract PDF rules');
    } finally {
      setIsUploading(false);
    }
  };

  const handleStatusChange = async (ruleId, newStatus) => {
    try {
      const updated = await updateRuleStatus(ruleId, newStatus);
      if (currentPolicy) {
        const updatedRules = currentPolicy.rules.map(r => r.id === ruleId ? updated : r);
        setCurrentPolicy({
          ...currentPolicy,
          rules: updatedRules,
          approved_rules: updatedRules.filter(r => r.status === 'approved').length,
        });
      }
      loadPoliciesList();
    } catch (err) {
      alert(err.message || 'Failed to update rule status');
    }
  };

  const handleApproveAll = async () => {
    if (!currentPolicy || !currentPolicy.rules) return;
    const unapproved = currentPolicy.rules.filter(r => r.status !== 'approved');
    for (const rule of unapproved) {
      await handleStatusChange(rule.id, 'approved');
    }
  };

  return (
    <div className="animate-fade">
      {/* Header section */}
      <div style={{ marginBottom: '28px' }}>
        <h1 style={{ fontSize: '1.8rem', fontWeight: 800, marginBottom: '6px' }}>
          Policy Studio
        </h1>
        <p style={{ color: 'var(--text-muted)', fontSize: '0.92rem' }}>
          Upload policy PDFs, review LLM-extracted rules, and enforce human verification before scanning telemetry.
        </p>
      </div>

      {errorMessage && (
        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: '10px',
          padding: '14px 18px',
          borderRadius: 'var(--radius-md)',
          background: 'var(--fail-bg)',
          border: '1px solid var(--fail-border)',
          color: '#F87171',
          marginBottom: '20px',
        }}>
          <AlertCircle size={18} />
          <span>{errorMessage}</span>
        </div>
      )}

      {/* Grid: Upload & Selector left, Rules list right */}
      <div style={{ display: 'grid', gridTemplateColumns: '360px 1fr', gap: '28px' }}>
        {/* Left column */}
        <div>
          <UploadZone onUpload={handleUpload} isUploading={isUploading} />

          {/* Uploaded policies library */}
          <div className="glass-card" style={{ marginTop: '20px', padding: '20px' }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '14px' }}>
              <h3 style={{ fontSize: '0.95rem', fontWeight: 700, color: 'var(--text-main)' }}>
                Policy Library
              </h3>
              <button
                onClick={loadPoliciesList}
                style={{ background: 'none', border: 'none', color: 'var(--text-dim)', cursor: 'pointer' }}
              >
                <RefreshCw size={14} />
              </button>
            </div>

            {policies.length === 0 ? (
              <p style={{ fontSize: '0.82rem', color: 'var(--text-dim)', fontStyle: 'italic' }}>
                No policies uploaded yet. Drop a PDF above.
              </p>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                {policies.map(p => {
                  const isSelected = p.id === selectedPolicyId;
                  const allAppr = p.total_rules > 0 && p.approved_rules === p.total_rules;

                  return (
                    <div
                      key={p.id}
                      onClick={() => setSelectedPolicyId(p.id)}
                      style={{
                        padding: '12px 14px',
                        borderRadius: 'var(--radius-sm)',
                        background: isSelected ? 'rgba(99, 102, 241, 0.15)' : 'rgba(255, 255, 255, 0.02)',
                        border: `1px solid ${isSelected ? 'var(--primary)' : 'rgba(255, 255, 255, 0.04)'}`,
                        cursor: 'pointer',
                        transition: 'all 0.2s',
                      }}
                    >
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
                        <FileText size={15} color={isSelected ? 'var(--primary)' : 'var(--text-muted)'} />
                        <span style={{ fontSize: '0.88rem', fontWeight: 600, color: isSelected ? '#fff' : 'var(--text-main)' }}>
                          {p.title || p.filename}
                        </span>
                      </div>
                      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                        <span>{p.total_rules} rules</span>
                        <span style={{ color: allAppr ? 'var(--pass)' : 'var(--high)' }}>
                          {p.approved_rules} / {p.total_rules} approved
                        </span>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>

        {/* Right column: Rules Review Workspace */}
        <div>
          {loadingDetails ? (
            <div style={{ padding: '60px 0', textAlign: 'center', color: 'var(--text-muted)' }}>
              Loading policy rules...
            </div>
          ) : !currentPolicy ? (
            <div className="glass-card" style={{ padding: '60px 24px', textAlign: 'center' }}>
              <FileText size={48} color="var(--text-dim)" style={{ marginBottom: '14px' }} />
              <h3 style={{ fontSize: '1.1rem', marginBottom: '6px' }}>No Policy Selected</h3>
              <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
                Upload a policy PDF or choose one from the library to review extracted rules.
              </p>
            </div>
          ) : (
            <div>
              {/* Approval Progress Banner */}
              <ApprovalBanner
                rules={currentPolicy.rules || []}
                onGoToScanner={() => onSelectPolicyForScan(currentPolicy.id)}
              />

              {/* Rules List Header */}
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '16px' }}>
                <div>
                  <h3 style={{ fontSize: '1.2rem', fontWeight: 700 }}>
                    Extracted Compliance Rules ({currentPolicy.rules?.length || 0})
                  </h3>
                  <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>
                    Review each rule below. You must approve all rules before running scans.
                  </p>
                </div>

                <button
                  onClick={handleApproveAll}
                  className="btn btn-secondary btn-sm"
                  style={{ gap: '6px' }}
                >
                  <CheckCheck size={15} />
                  Approve All Rules
                </button>
              </div>

              {/* List of rules */}
              {currentPolicy.rules?.map(rule => (
                <RuleCard
                  key={rule.id}
                  rule={rule}
                  onStatusChange={handleStatusChange}
                />
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
