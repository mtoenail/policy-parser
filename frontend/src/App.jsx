import React, { useState, useEffect } from 'react';
import { Nav } from './components/shared/Nav';
import { PolicyStudio } from './components/PolicyStudio/PolicyStudio';
import { ComplianceScanner } from './components/ComplianceScanner/ComplianceScanner';
import { fetchHealth } from './api';
import './styles/index.css';

export function App() {
  const [activeTab, setActiveTab] = useState('studio'); // 'studio' | 'scanner'
  const [health, setHealth] = useState(null);
  const [preselectedPolicyId, setPreselectedPolicyId] = useState(null);

  useEffect(() => {
    fetchHealth()
      .then(setHealth)
      .catch((err) => console.warn('Health check failed:', err));
  }, []);

  const handleGoToScannerWithPolicy = (policyId) => {
    setPreselectedPolicyId(policyId);
    setActiveTab('scanner');
  };

  return (
    <div className="app-container">
      {/* Top Navbar */}
      <Nav activeTab={activeTab} setActiveTab={setActiveTab} health={health} />

      {/* Main Workspace View */}
      <main>
        {activeTab === 'studio' ? (
          <PolicyStudio onSelectPolicyForScan={handleGoToScannerWithPolicy} />
        ) : (
          <ComplianceScanner preselectedPolicyId={preselectedPolicyId} />
        )}
      </main>
    </div>
  );
}

export default App;
