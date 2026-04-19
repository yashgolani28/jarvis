import React, { useEffect, useRef } from 'react';
import {
  Send,
  Mic,
  Bot,
  User,
  Sun,
  Moon,
  Loader2,
} from 'lucide-react';
import ReactMarkdown from 'react-markdown';

interface Message {
  role: 'user' | 'assistant' | 'tool';
  content: string;
  id: string;
  isStreaming?: boolean;
  revealedContent?: string;
}

interface ChatPanelProps {
  messages: Message[];
  inputValue: string;
  setInputValue: (val: string) => void;
  status: string;
  isRecording: boolean;
  onSend: () => void;
  onToggleVoice: () => void;
  partialTranscription: string;
}


const MessageBubble: React.FC<{ message: Message }> = ({ message }) => {
  const isUser = message.role === 'user';

  return (
    <div
      className="fade-in"
      style={{
        display: 'flex',
        gap: '12px',
        alignItems: 'flex-start',
        flexDirection: isUser ? 'row-reverse' : 'row',
      }}
    >
      <div
        style={{
          width: '34px',
          height: '34px',
          borderRadius: '999px',
          border: '1px solid var(--border)',
          background: 'var(--panel-2)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          color: 'var(--text)',
          flexShrink: 0,
        }}
      >
        {isUser ? <User size={16} /> : <Bot size={16} />}
      </div>

      <div
        style={{
          maxWidth: '82%',
          padding: '12px 14px',
          borderRadius: '16px',
          border: '1px solid var(--border)',
          background: isUser ? 'var(--panel-2)' : 'var(--panel)',
          color: 'var(--text)',
          boxShadow: 'var(--shadow)',
        }}
      >
        <div className="markdown-content">
          {message.role === 'assistant' && message.isStreaming && !message.revealedContent ? (
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--muted)', fontSize: '13px', fontStyle: 'italic' }}>
              <Loader2 size={14} className="animate-spin" style={{ animation: 'spin 1.5s linear infinite' }} />
              Jarvis is thinking...
            </div>
          ) : (
            <ReactMarkdown>
              {message.revealedContent || message.content}
            </ReactMarkdown>

          )}
        </div>

      </div>
    </div>
  );
};

const ChatPanel: React.FC<ChatPanelProps> = ({
  messages,
  inputValue,
  setInputValue,
  isRecording,
  onSend,
  onToggleVoice,
  partialTranscription,
}) => {
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, status]);

  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        height: '100%',
        background: 'var(--panel)',
        color: 'var(--text)',
      }}
    >

      <div
        ref={scrollRef}
        style={{
          flex: 1,
          minHeight: 0,
          overflowY: 'auto',
          padding: '18px',
          display: 'flex',
          flexDirection: 'column',
          gap: '16px',
          background: 'var(--bg)',
        }}
      >
        {messages.length === 0 && (
          <div
            style={{
              height: '100%',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              color: 'var(--muted)',
              fontSize: '14px',
              textAlign: 'center',
            }}
          >
            Start a conversation
          </div>
        )}

        {messages.map((message) => (
          <MessageBubble key={message.id} message={message} />
        ))}

        {status === 'THINKING' && (
          <div
            className="fade-in"
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '10px',
              color: 'var(--muted)',
              fontSize: '14px',
            }}
          >
            <Loader2 size={16} style={{ animation: 'spin 1s linear infinite' }} />
            Thinking...
          </div>
        )}
      </div>

      <div
        style={{
          padding: '16px',
          borderTop: '1px solid var(--border)',
          background: 'var(--panel)',
        }}
      >
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '10px',
            border: '1px solid var(--border)',
            borderRadius: '14px',
            padding: '8px',
            background: 'var(--input-bg)',
          }}
        >
          <input
            type="text"
            placeholder={isRecording ? 'Listening...' : 'Type a message'}
            value={isRecording ? partialTranscription : inputValue}
            onChange={(e) => setInputValue(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && onSend()}
            style={{
              flex: 1,
              border: 'none',
              outline: 'none',
              background: 'transparent',
              color: 'var(--text)',
              padding: '10px 8px',
            }}
          />

          <button
            onClick={onToggleVoice}
            style={{
              width: '40px',
              height: '40px',
              borderRadius: '10px',
              border: '1px solid var(--border)',
              background: isRecording ? 'var(--text)' : 'var(--panel-2)',
              color: isRecording ? 'var(--bg)' : 'var(--text)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              cursor: 'pointer',
              flexShrink: 0,
            }}
            title="Voice input"
          >
            <Mic size={16} />
          </button>

          <button
            onClick={onSend}
            style={{
              height: '40px',
              padding: '0 14px',
              borderRadius: '10px',
              border: '1px solid var(--border)',
              background: 'var(--text)',
              color: 'var(--bg)',
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              cursor: 'pointer',
              fontWeight: 600,
              flexShrink: 0,
            }}
          >
            <Send size={14} />
            Send
          </button>
        </div>
      </div>
    </div>
  );
};

export default ChatPanel;