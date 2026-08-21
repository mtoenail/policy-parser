import React, { useState, useEffect } from 'react';
import { ScoreGauge } from './ScoreGauge';
import { EvidenceInput } from './EvidenceInput';
import { AssetCard } from './AssetCard';
import { ScanHistory } from './ScanHistory';
import { fetchPolicies, fetchScans, fetchScanDetails, runScan } from '../../api';
import { Activity, AlertCircle, Sparkles } from 'lucide-react';

export function ComplianceScanner({ preselectedPolicyId }) {
  const [policies, setPolicies] = useState([]);
  const [selectedPolicyId, setSelectedPolicyId] = useState(preselectedPolicyId || '');
  const [evidenceText, setEvidenceText] = useState('');
  const [isRunning, setIsRunning] = useState(false);
  const [currentScan, setCurrentScan] = useState(null);
  const [pastScans, setPastScans] = useState([]);
  const [scanError, setScanError] = useState(null);

  const loadInitialData = async () => {
    try {
      const pols = await fetchPolicies();
      setPolicies(pols);

      // Auto-select first fully approved policy if none preselected
      if (!selectedPolicyId && pols.length > 0) {
        const firstApproved = pols.find(p => p.total_rules > 0 && p.approved_rules === p.total_rules);
        if (firstApproved) {
          setSelectedPolicyId(firstApproved.id);
        } else {
          setSelectedPolicyId(pols[0].id);
        }
      }

      const scans = await fetchScans();
      setPastScans(scans);
    } catch (err) {
      console.error('Failed to load scanner data:', err);
    }
  };

  useEffect(() => {
    loadInitialData();
  }, []);

  // Pre-load default sample evidence
  useEffect(() => {
    if (!evidenceText) {
      fetch('/sample_evidence/aws_infra_mixed.json')
        .then(res => res.json())
        .then(data => setEvidenceText(JSON.stringify(data, null, 2)))
        .catch(() => {});
    }
  }, []);

  const handleRunScan = async () => {
    setIsRunning(true);
    setScanError(null);
    try {
      const parsedEvidence = JSON.parse(evidenceText);
      const scanResult = await runScan(selectedPolicyId, parsedEvidence);
      setCurrentScan(scanResult);
      const updatedScans = await fetchScans();
      setPastScans(updatedScans);
    } catch (err) {
      setScanError(err.message || 'Scan failed to execute');
    } finally {
      setIsRunning(false);
    }
  };

  const handleSelectPastScan = async (scanId) => {
    try {
      const scanData = await fetchScanDetails(scanId);
      setCurrentScan(scanData);
      setSelectedPolicyId(scanData.policy_id);
    } catch (err) {
      alert('Failed to load past scan details: ' + err.message);
    }
  };

  // Group current scan results by asset_id
  const groupedAssetResults = currentScan?.results?.reduce((acc, curr) => {
    const aid = curr.asset_id || 'Global Asset';
    if (!acc[aid]) acc[aid] = [];
    acc[aid].push(curr);
    return acc;
  }, {}) || {};

  return (
    <div className="animate-fade">
      {/* Header */}
      <div style={{ marginBottom: '28px' }}>
        <h1 style={{ fontSize: '1.8rem', fontWeight: 800, marginBottom: '6px' }}>
          Compliance Scanner
        </h1>
        <p style={{ color: 'var(--text-muted)', fontSize: '0.92rem' }}>
          Submit real-time infrastructure telemetry JSON against approved policy rules for instant deterministic audit verification.
        </p>
      </div>

      {scanError && (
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
          <div>
            <strong>Scan Gate Exception: </strong>
            <span>{scanError}</span>
          </div>
        </div>
      )}

      {/* Main Scanner Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: '460px 1fr', gap: '28px', alignItems: 'start' }}>
        {/* Left: Input */}
        <EvidenceInput
          policies={policies}
          selectedPolicyId={selectedPolicyId}
          setSelectedPolicyId={setSelectedPolicyId}
          evidenceText={evidenceText}
          setEvidenceText={setEvidenceText}
          onRunScan={handleRunScan}
          isRunning={isRunning}
        />

        {/* Right: Results Dashboard */}
        <div>
          {currentScan ? (
            <div>
              {/* Score Gauge Summary */}
              <ScoreGauge
                score={currentScan.compliance_score}
                passed={currentScan.passed}
                failed={currentScan.failed}
                skipped={currentScan.skipped}
                errors={currentScan.errors}
                totalChecks={currentScan.total_checks}
              />

              {/* Per-Asset Breakdowns */}
              <h3 style={{ fontSize: '1.1rem', fontWeight: 700, marginBottom: '14px' }}>
                Asset Breakdown & Telemetry Checks ({Object.keys(groupedAssetResults).length} assets)
              </h3>

              {Object.entries(groupedAssetResults).map(([assetId, resList]) => (
                <AssetCard key={assetId} assetId={assetId} results={resList} />
              ))}
            </div>
          ) : (
            <div className="glass-card" style={{ padding: '60px 24px', textAlign: 'center' }}>
              <Activity size={48} color="var(--text-dim)" style={{ marginBottom: '14px' }} />
              <h3 style={{ fontSize: '1.1rem', marginBottom: '6px' }}>Ready to Execute Compliance Scan</h3>
              <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
                Select an approved policy, paste telemetry evidence JSON on the left, and click <strong>"Run Compliance Scan"</strong>.
              </p>
            </div>
          )}
        </div>
      </div>

      {/* Historical Audit Trail */}
      <ScanHistory
        scans={pastScans}
        selectedScanId={currentScan?.id}
        onSelectScan={handleSelectPastScan}
        currentScanData={currentScan}
      />
    </div>
  );
}
