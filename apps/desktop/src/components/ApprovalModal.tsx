import React from 'react';
import { ShieldAlert, Check, X } from 'lucide-react';

interface ApprovalProps {
  isOpen: boolean;
  toolName: string;
  args: unknown;
  onApprove: () => void;
  onReject: () => void;
}

const ApprovalModal: React.FC<ApprovalProps> = ({
  isOpen,
  toolName,
  args,
  onApprove,
  onReject,
}) => {
  if (!isOpen) return null;

  return (
    <div
      style={{
        position: 'absolute',
        inset: 0,
        background: 'rgba(0, 0, 0, 0.45)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        zIndex: 100,
        padding: '24px',
      }}
    >
      <div
        style={{
          width: '100%',
          maxWidth: '460px',
          background: 'var(--panel)',
          color: 'var(--text)',
          border: '1px solid var(--border)',
          borderRadius: '16px',
          boxShadow: 'var(--shadow)',
          padding: '20px',
        }}
      >
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '10px',
            marginBottom: '14px',
          }}
        >
          <ShieldAlert size={20} />
          <h2 style={{ fontSize: '18px', fontWeight: 600 }}>Approval required</h2>
        </div>

        <p style={{ fontSize: '14px', color: 'var(--muted)', marginBottom: '12px' }}>
          Review the exact action and arguments. Approval expires after 60 seconds.
        </p>

        <div
          style={{
            background: 'var(--panel-2)',
            border: '1px solid var(--border)',
            borderRadius: '12px',
            padding: '12px',
            marginBottom: '16px',
          }}
        >
          <div style={{ fontWeight: 600, marginBottom: '8px' }}>{toolName}</div>
          <pre
            style={{
              margin: 0,
              maxHeight: '180px',
              overflow: 'auto',
              fontSize: '12px',
              lineHeight: 1.5,
              color: 'var(--muted)',
            }}
          >
            {JSON.stringify(args, null, 2)}
          </pre>
        </div>

        <div style={{ display: 'flex', gap: '10px' }}>
          <button
            onClick={onReject}
            style={{
              flex: 1,
              height: '40px',
              borderRadius: '10px',
              border: '1px solid var(--border)',
              background: 'transparent',
              color: 'var(--text)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              gap: '8px',
              cursor: 'pointer',
            }}
          >
            <X size={16} />
            Deny
          </button>

          <button
            onClick={onApprove}
            style={{
              flex: 1,
              height: '40px',
              borderRadius: '10px',
              border: '1px solid var(--border)',
              background: 'var(--text)',
              color: 'var(--bg)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              gap: '8px',
              cursor: 'pointer',
              fontWeight: 600,
            }}
          >
            <Check size={16} />
            Approve
          </button>
        </div>
      </div>
    </div>
  );
};

export default ApprovalModal;