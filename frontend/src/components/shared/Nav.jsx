import React from 'react';
import { ShieldCheck, FileText, Activity, Zap, CheckCircle2, AlertCircle } from 'lucide-react';

export function Nav({ activeTab, setActiveTab, health }) {
  return (
    <header style={{
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'space-between',
      padding: '20px 0',
      marginBottom: '32px',
      borderBottom: '1px solid var(--border-color)',
    }}>
      {/* Brand Logo */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
        <div style={{
          width: '42px',
          height: '42px',
          borderRadius: '12px',
          background: 'linear-gradient(135deg, #6366F1 0%, #8B5CF6 100%)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          boxShadow: '0 0 20px rgba(99, 102, 241, 0.4)',
        }}>
          <Zap size={22} color="#fff" />
        </div>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <h2 style={{ fontSize: '1.3rem', fontWeight: 800, background: 'linear-gradient(to right, #fff, #9CA3AF)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent' }}>
              FLYYY.AI
            </h2>
            <span style={{
              fontSize: '0.68rem',
              fontWeight: 700,
              padding: '2px 6px',
              borderRadius: '4px',
              background: 'rgba(99, 102, 241, 0.2)',
              color: '#A5B4FC',
              border: '1px solid rgba(99, 102, 241, 0.3)'
            }}>
              V1.0
            </span>
          </div>
          <p style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
            Policy Parser & Deterministic Compliance Engine
          </p>
        </div>
      </div>

      {/* Navigation Switcher */}
      <nav style={{
        display: 'flex',
        background: 'rgba(0, 0, 0, 0.35)',
        padding: '4px',
        borderRadius: 'var(--radius-md)',
        border: '1px solid var(--border-color)',
      }}>
        <button
          onClick={() => setActiveTab('studio')}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            padding: '8px 18px',
            borderRadius: 'var(--radius-sm)',
            border: 'none',
            fontSize: '0.88rem',
            fontWeight: 600,
            cursor: 'pointer',
            background: activeTab === 'studio' ? 'var(--primary)' : 'transparent',
            color: activeTab === 'studio' ? '#fff' : 'var(--text-muted)',
            transition: 'all 0.2s',
          }}
        >
          <FileText size={16} />
          Policy Studio
        </button>

        <button
          onClick={() => setActiveTab('scanner')}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            padding: '8px 18px',
            borderRadius: 'var(--radius-sm)',
            border: 'none',
            fontSize: '0.88rem',
            fontWeight: 600,
            cursor: 'pointer',
            background: activeTab === 'scanner' ? 'var(--primary)' : 'transparent',
            color: activeTab === 'scanner' ? '#fff' : 'var(--text-muted)',
            transition: 'all 0.2s',
          }}
        >
          <Activity size={16} />
          Compliance Scanner
        </button>
      </nav>

      {/* Health status */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: '6px',
          fontSize: '0.78rem',
          color: health ? 'var(--pass)' : 'var(--fail)',
          background: health ? 'var(--pass-bg)' : 'var(--fail-bg)',
          padding: '6px 12px',
          borderRadius: 'var(--radius-full)',
          border: `1px solid ${health ? 'var(--pass-border)' : 'var(--fail-border)'}`,
        }}>
          {health ? <CheckCircle2 size={13} /> : <AlertCircle size={13} />}
          <span>{health ? (health.offline_mode ? 'Backend (Offline Mock)' : 'Backend (Gemini Live)') : 'Connecting...'}</span>
        </div>
      </div>
    </header>
  );
}
