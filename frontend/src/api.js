const API_BASE = '/api';

export async function fetchHealth() {
  const res = await fetch(`${API_BASE}/health`);
  if (!res.ok) throw new Error('Health check failed');
  return res.json();
}

export async function uploadPolicyPdf(file) {
  const formData = new FormData();
  formData.append('file', file);
  const res = await fetch(`${API_BASE}/policies/upload`, {
    method: 'POST',
    body: formData,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Upload failed' }));
    throw new Error(typeof err.detail === 'string' ? err.detail : JSON.stringify(err.detail));
  }
  return res.json();
}

export async function fetchPolicies() {
  const res = await fetch(`${API_BASE}/policies`);
  if (!res.ok) throw new Error('Failed to fetch policies');
  return res.json();
}

export async function fetchPolicyDetails(policyId) {
  const res = await fetch(`${API_BASE}/policies/${policyId}`);
  if (!res.ok) throw new Error('Failed to fetch policy details');
  return res.json();
}

export async function updateRuleStatus(ruleId, status) {
  const res = await fetch(`${API_BASE}/rules/${ruleId}/status`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ status }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Status update failed' }));
    throw new Error(err.detail || 'Failed to update rule status');
  }
  return res.json();
}

export async function runScan(policyId, evidence) {
  const res = await fetch(`${API_BASE}/scans/run`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ policy_id: policyId, evidence }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Scan failed' }));
    const errorMsg = typeof err.detail === 'object' && err.detail.message
      ? err.detail.message
      : (typeof err.detail === 'string' ? err.detail : 'Scan failed to execute');
    const error = new Error(errorMsg);
    error.rawDetail = err.detail;
    throw error;
  }
  return res.json();
}

export async function fetchScans() {
  const res = await fetch(`${API_BASE}/scans`);
  if (!res.ok) throw new Error('Failed to fetch scans');
  return res.json();
}

export async function fetchScanDetails(scanId) {
  const res = await fetch(`${API_BASE}/scans/${scanId}`);
  if (!res.ok) throw new Error('Failed to fetch scan details');
  return res.json();
}
