import React from 'react';
import { CheckCircle2, XCircle, SkipForward, AlertOctagon, Clock } from 'lucide-react';

export function StatusBadge({ status }) {
  const st = (status || 'draft').toLowerCase();

  const config = {
    pass: { label: 'PASS', icon: CheckCircle2, className: 'badge-pass' },
    fail: { label: 'FAIL', icon: XCircle, className: 'badge-fail' },
    skip: { label: 'SKIP', icon: SkipForward, className: 'badge-skip' },
    error: { label: 'ERROR', icon: AlertOctagon, className: 'badge-error' },
    draft: { label: 'DRAFT', icon: Clock, className: 'badge-draft' },
    approved: { label: 'APPROVED', icon: CheckCircle2, className: 'badge-approved' },
    rejected: { label: 'REJECTED', icon: XCircle, className: 'badge-rejected' },
  };

  const { label, icon: Icon, className } = config[st] || config.draft;

  return (
    <span className={`badge ${className}`}>
      <Icon size={12} strokeWidth={2.5} />
      {label}
    </span>
  );
}
