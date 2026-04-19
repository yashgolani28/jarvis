import React from 'react';
import { getCurrentWindow } from '@tauri-apps/api/window';
import { X, Minus, Square, Layers, Sun, Moon } from 'lucide-react';

interface TitleBarProps {
  isPillMode: boolean;
  onTogglePill: () => void;
  status: string;
  theme: 'dark' | 'light';
  onToggleTheme: () => void;
}

const controlButtonStyle: React.CSSProperties = {
  width: '32px',
  height: '32px',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  background: 'transparent',
  border: 'none',
  color: 'var(--muted)',
  cursor: 'pointer',
  borderRadius: '8px',
};

const getStatusLabel = (status: string) => {
  switch (status) {
    case 'LISTENING':
      return 'Listening';
    case 'THINKING':
      return 'Thinking';
    case 'SPEAKING':
      return 'Speaking';
    default:
      return 'Idle';
  }
};

const StatusPill: React.FC<{ status: string }> = ({ status }) => {
  return (
    <div
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: '8px',
        padding: '4px 10px',
        border: '1px solid var(--border)',
        borderRadius: '999px',
        background: 'var(--panel-2)',
        color: 'var(--muted)',
        fontSize: '11px',
        fontWeight: 500,
      }}
    >
      <span
        style={{
          width: '6px',
          height: '6px',
          borderRadius: '999px',
          background: 'var(--text)',
          animation: status !== 'IDLE' ? 'statusPulse 1s infinite' : 'none',
        }}
      />
      {getStatusLabel(status)}
    </div>
  );
};

const TitleBar: React.FC<TitleBarProps> = ({
  isPillMode,
  onTogglePill,
  status,
  theme,
  onToggleTheme,
}) => {
  const appWindow = getCurrentWindow();

  return (
    <div
      data-tauri-drag-region
      style={{
        height: '48px',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '0 12px 0 16px',
        background: 'var(--panel)',
        borderBottom: '1px solid var(--border)',
        userSelect: 'none',
      }}
    >
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: '12px',
        }}
      >
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '10px',
            color: 'var(--text)',
            pointerEvents: 'none',
          }}
        >
          <div
            style={{
              width: '10px',
              height: '10px',
              borderRadius: '999px',
              background: 'var(--accent)',
              opacity: 0.9,
            }}
          />
          <span style={{ fontSize: '13px', fontWeight: 600, letterSpacing: '0.05em' }}>JARVIS</span>
        </div>

        <StatusPill status={status} />
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
        <button
          onClick={onToggleTheme}
          style={{
            ...controlButtonStyle,
            marginRight: '8px',
          }}
          title={`Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`}
        >
          {theme === 'dark' ? <Sun size={16} /> : <Moon size={16} />}
        </button>

        <div style={{ width: '1px', height: '16px', background: 'var(--border)', margin: '0 8px' }} />
        <button
          onClick={onTogglePill}
          style={controlButtonStyle}
          title={isPillMode ? 'Expand' : 'Compact mode'}
        >
          <Layers size={16} />
        </button>

        <button onClick={() => appWindow.minimize()} style={controlButtonStyle} title="Minimize">
          <Minus size={16} />
        </button>

        <button onClick={() => appWindow.toggleMaximize()} style={controlButtonStyle} title="Maximize">
          <Square size={14} />
        </button>

        <button
          onClick={() => appWindow.close()}
          style={{
            ...controlButtonStyle,
            color: 'var(--muted)',
          }}
          title="Close"
        >
          <X size={16} />
        </button>
      </div>
    </div>
  );
};

export default TitleBar;