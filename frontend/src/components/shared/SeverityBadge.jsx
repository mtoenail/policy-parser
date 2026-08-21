import React from 'react';
import { AlertCircle, AlertTriangle, ShieldAlert, Shield } from 'lucide-react';

export function SeverityBadge({ severity }) {
  const sev = (severity || 'medium').toLowerCase();
  
  const config = {
    critical: { label: 'CRITICAL (W:10)', icon: ShieldAlert, className: 'badge-critical' },
    high: { label: 'HIGH (W:5)', icon: AlertCircle, className: 'badge-high' },
    medium: { label: 'MEDIUM (W:2)', icon: AlertTriangle, className: 'badge-medium' },
    low: { label: 'LOW (W:1)', icon: Shield, className: 'badge-low' },
  };

  const { label, icon: Icon, className } = config[sev] || config.medium;

  return (
    <span className={`badge ${className}`}>
      <Icon size={12} strokeWidth={2.5} />
      {label}
    </span>
  );
}
