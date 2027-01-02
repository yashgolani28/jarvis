import React, { useState, useEffect, useRef } from 'react';
import './styles/index.css';
import NeuralSphere from './components/NeuralSphere';
import ChatPanel from './components/ChatPanel';
import TitleBar from './components/TitleBar';
import ApprovalModal from './components/ApprovalModal';
import { getCurrentWindow, LogicalSize } from '@tauri-apps/api/window';

interface Message {
  role: 'user' | 'assistant' | 'tool';
  content: string;
  revealedContent?: string;
  id: string;
  isStreaming?: boolean;
}

const App: React.FC = () => {
  const [messages, setMessages] = useState<Message[]>([]);
  const [inputValue, setInputValue] = useState('');
  const [status, setStatus] = useState('IDLE');
  const [isRecording, setIsRecording] = useState(false);
  const [isPillMode, setIsPillMode] = useState(false);
  const [theme, setTheme] = useState<'dark' | 'light'>('dark');
  const [partialTranscription, setPartialTranscription] = useState('');
  const ws = useRef<WebSocket | null>(null);
  const [token, setToken] = useState('');
  const [workflowOpen, setWorkflowOpen] = useState(false);
  const [library, setLibrary] = useState<{runs: {id:string;name:string;state:string;completed:number;total:number}[];templates:{id:string;name:string;plan:unknown}[]}>({runs:[],templates:[]});
  const [workflowText, setWorkflowText] = useState('{"name":"System check","steps":[{"tool":"get_system_stats","arguments":{}}]}');
  const [workflowError, setWorkflowError] = useState('');
  const [connected, setConnected] = useState(false);
  const [connecting, setConnecting] = useState(false);
  const [connectionError, setConnectionError] = useState('');
  const [approval, setApproval] = useState<{request_id: string; tool_name: string; arguments: unknown} | null>(null);

  useEffect(() => () => ws.current?.close(), []);

  const connect = () => {
    if (connecting || token.length < 32) return;
    setConnecting(true);
    setConnectionError('');
    const socket = new WebSocket('ws://127.0.0.1:8000/ws');
    ws.current = socket;
    socket.onopen = () => {
      socket.send(JSON.stringify({type: 'AUTH', token}));
      setToken('');
    };

    socket.onmessage = (event) => {
      if (ws.current !== socket) return;
      const data = JSON.parse(event.data);
      if (data.type === 'authenticated') {
        setConnected(true);
        setConnecting(false);
      } else if (data.type === 'approval_requested') {
        setApproval(data);
        setIsPillMode(false);
        try {
          const appWindow = getCurrentWindow();
          void appWindow.setResizable(true).then(() => appWindow.setSize(new LogicalSize(1000, 800))).catch(() => {});
        } catch { /* Dev browser has no native window API. */ }
      } else if (data.type === 'approval_closed') {
        setApproval(prev => prev?.request_id === data.request_id ? null : prev);
      } else if (data.type === 'workflow_started' || data.type === 'workflow_step' || data.type === 'workflow_finished') {
        const content = data.type === 'workflow_started' ? `Workflow: ${data.name} (${data.total} steps)` : data.type === 'workflow_finished' ? `Workflow ${data.state}: ${data.completed} completed` : `Step ${data.step}: ${data.tool} (${data.state})${data.elapsed_ms !== undefined ? ` ${data.elapsed_ms} ms` : ''}${data.result !== undefined ? `\n${JSON.stringify(data.result, null, 2)}` : ''}`;
        setMessages(prev => [...prev, {role:'assistant', content, revealedContent:content, id: crypto.randomUUID()}]);
      } else if (data.type === 'workflow_library') {
        setLibrary({runs:data.runs, templates:data.templates});
      } else if (data.type === 'workflow_error') {
        setWorkflowError(data.message);
        setWorkflowOpen(true);
        setStatus('IDLE');
      } else if (data.type === 'busy') {
        setConnectionError('An agent task is already running.');
      } else if (data.type === 'status') {
        setStatus(data.status);
        setIsRecording(data.status === 'LISTENING');
        if (data.status !== 'LISTENING') setPartialTranscription('');

        // Finalize reveal on idle
        if (data.status === 'IDLE') {
          setMessages(prev => {
            if (prev.length === 0) return prev;
            const last = prev[prev.length - 1];
            if (last.role === 'assistant') {
              // Lock revealedContent to content to prevent any rephrasing jump
              return [...prev.slice(0, -1), {
                ...last,
                revealedContent: last.content, 
                isStreaming: false
              }];
            }
            return prev;
          });
        }


      } else if (data.type === 'partial_transcription') {
        setPartialTranscription(data.text);
      } else if (data.type === 'transcription') {
        setPartialTranscription('');
        setMessages(prev => [
          ...prev,
          { role: 'user', content: data.text, id: Date.now().toString() }
        ]);
      } else if (data.type === 'speech_start') {
        setMessages(prev => {
          const newMessages = [...prev];
          for (let i = newMessages.length - 1; i >= 0; i--) {
            if (newMessages[i].role === 'assistant') {
              const currentMsg = newMessages[i];
              const alreadyRevealed = currentMsg.revealedContent || '';
              
              if (!alreadyRevealed.trim().endsWith(data.text.trim())) {
                newMessages[i] = {
                  ...currentMsg,
                  revealedContent: alreadyRevealed + (alreadyRevealed ? ' ' : '') + data.text
                };
              }
              break;
            }
          }
          return newMessages;
        });

      } else if (data.type === 'content') {
        setMessages(prev => {
          const last = prev[prev.length - 1];
          // Only append if it's an assistant message that is actively streaming
          if (last && last.role === 'assistant' && last.isStreaming) {
            return [
              ...prev.slice(0, -1),
              { ...last, content: last.content + data.delta }
            ];
          } else {
            // New message block (e.g. first response or response after a tool)
            return [
              ...prev,
              {
                role: 'assistant',
                content: data.delta,
                revealedContent: '', 
                id: Date.now().toString(),
                isStreaming: true
              }
            ];
          }
        });
      }


    };


    socket.onclose = () => {
      if (ws.current !== socket) return;
      ws.current = null;
      setStatus('IDLE');
      setApproval(null);
      setConnecting(false);
      setConnected(false);
      setConnectionError('Disconnected. Check the backend and access token.');
      setMessages([]);
      setLibrary({runs:[],templates:[]});
    };
  };

  const decide = (approved: boolean) => {
    if (!approval || ws.current?.readyState !== WebSocket.OPEN) return;
    ws.current.send(JSON.stringify({
      type: 'APPROVAL_DECISION', request_id: approval.request_id, approved
    }));
    setApproval(null);
  };

  const toggleWorkflow = () => {
    setWorkflowOpen(!workflowOpen);
    if (!workflowOpen && ws.current?.readyState === WebSocket.OPEN) ws.current.send(JSON.stringify({type:'WORKFLOW_LIST'}));
  };
  const saveTemplate = () => {
    try {
      const workflow: unknown = JSON.parse(workflowText);
      if (ws.current?.readyState === WebSocket.OPEN) ws.current.send(JSON.stringify({type:'WORKFLOW_SAVE',workflow}));
      setWorkflowError('');
    } catch { setWorkflowError('Enter valid workflow JSON.'); }
  };
  const submitWorkflow = () => {
    if (ws.current?.readyState !== WebSocket.OPEN || status !== 'IDLE') return;
    try {
      const workflow: unknown = JSON.parse(workflowText);
      ws.current.send(JSON.stringify({type:'WORKFLOW_START', workflow}));
      setWorkflowOpen(false);
      setWorkflowError('');
      setStatus('THINKING');
    } catch { setWorkflowError('Enter valid workflow JSON.'); }
  };

  const cancelTask = () => {
    if (ws.current?.readyState === WebSocket.OPEN) {
      ws.current.send(JSON.stringify({type: 'CANCEL'}));
    }
  };

  const handleSend = () => {
    if (!inputValue.trim() || ws.current?.readyState !== WebSocket.OPEN || status !== 'IDLE' || approval) return;
    const userMessage: Message = { role: 'user', content: inputValue, id: Date.now().toString() };
    setMessages(prev => [...prev, userMessage]);
    ws.current.send(JSON.stringify({ prompt: inputValue }));
    setInputValue('');
    setStatus('THINKING');
  };

  const toggleVoice = () => {
    if (ws.current?.readyState !== WebSocket.OPEN || status !== 'IDLE' || approval) return;
    if (!isRecording) {
      ws.current.send(JSON.stringify({ type: 'START_LISTENING' }));
      setIsRecording(true);
      setStatus('LISTENING');
    }
  };

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
  }, [theme]);

  const toggleTheme = () => {
    setTheme(prev => prev === 'dark' ? 'light' : 'dark');
  };

  const togglePill = async () => {
    const appWindow = getCurrentWindow();
    if (isPillMode) {
      await appWindow.setSize(new LogicalSize(1000, 800));
      await appWindow.setResizable(true);
      setIsPillMode(false);
    } else {
      await appWindow.setSize(new LogicalSize(400, 80));
      await appWindow.setResizable(false);
      setIsPillMode(true);
    }
  };

  if (!connected) {
    return (
      <main className="app-wrapper" style={{justifyContent: 'center', alignItems: 'center', padding: 24}}>
        <form onSubmit={event => { event.preventDefault(); connect(); }} style={{width: '100%', maxWidth: 400, display: 'grid', gap: 14}}>
          <h1>Connect to Jarvis</h1>
          <p style={{color: 'var(--muted)'}}>Enter the access token configured in your local backend.</p>
          <label htmlFor="local-token">Local access token</label>
          <input id="local-token" type="password" autoComplete="off" value={token}
            onChange={event => setToken(event.target.value)} style={{padding: 12, borderRadius: 8, border: '1px solid var(--border)', background: 'var(--input-bg)', color: 'var(--text)'}} />
          <button type="submit" disabled={connecting || token.length < 32} style={{padding: 12, borderRadius: 8}}> {connecting ? 'Connecting…' : 'Connect'} </button>
          {connectionError && <p role="alert">{connectionError}</p>}
        </form>
      </main>
    );
  }

  return (
    <div className={`app-wrapper ${isPillMode ? 'pill' : ''}`}>
      {!isPillMode && (
        <TitleBar
          isPillMode={isPillMode}
          onTogglePill={togglePill}
          status={status}
          theme={theme}
          onToggleTheme={toggleTheme}
        />
      )}

      {!isPillMode && status === 'IDLE' && <button onClick={toggleWorkflow} style={{alignSelf:'flex-end', margin:'4px 12px', padding:'6px 12px'}}>Run workflow</button>}
      {workflowOpen && !isPillMode && <section aria-label="Workflow editor" style={{padding:12, display:'grid', gap:8}}>
        <label htmlFor="workflow-json">Workflow JSON (up to 12 steps)</label>
        <textarea id="workflow-json" rows={5} value={workflowText} onChange={e => setWorkflowText(e.target.value)} style={{background:'var(--panel)',color:'var(--text)',padding:8}} />
        {workflowError && <p role="alert">{workflowError}</p>}
        <div style={{display:'flex',gap:8}}><button onClick={submitWorkflow} disabled={status !== 'IDLE'}>Run</button><button onClick={saveTemplate}>Save template locally</button></div><p style={{color:'var(--muted)',fontSize:12}}>Templates include arguments. Avoid saving credentials or sensitive data.</p>
        <div style={{maxHeight:130,overflow:'auto'}}><strong>Saved templates</strong>
          {library.templates.map(t => <div key={t.id} style={{display:'flex',gap:8,alignItems:'center'}}><button onClick={() => setWorkflowText(JSON.stringify(t.plan,null,2))}>{t.name}</button><button onClick={() => { if (window.confirm('Delete this saved template?')) ws.current?.send(JSON.stringify({type:'WORKFLOW_DELETE',id:t.id})); }}>Delete</button></div>)}
          <strong>Recent runs</strong>{library.runs.slice(0,10).map(run => <div key={run.id}>{run.name}: {run.state} ({run.completed}/{run.total})</div>)}
        </div>
      </section>}
      {!isPillMode && status !== 'IDLE' && <button onClick={cancelTask} style={{alignSelf: 'flex-end', margin: '4px 12px', padding: '6px 12px'}}>Cancel task</button>}
      {approval && <ApprovalModal isOpen toolName={approval.tool_name} args={approval.arguments}
        onApprove={() => decide(true)} onReject={() => decide(false)} />}
      <div className="main-container">
        {/* Global HUD Layer */}
        <div className="hud-overlay">
          <div className="hud-corner tl" />
          <div className="hud-corner tr" />
          <div className="hud-corner bl" />
          <div className="hud-corner br" />
          <div className="scanlines" />
        </div>

        <div className="brain-panel">
          <NeuralSphere status={status} />
          {isPillMode && (
            <div
              style={{ position: 'absolute', inset: 0, cursor: 'pointer', zIndex: 10 }}
              onClick={togglePill}
              title="Double click to expand"
              onDoubleClick={togglePill}
            />
          )}
        </div>

        {!isPillMode && (
          <div className="chat-panel-container">
            <ChatPanel
              messages={messages}
              inputValue={inputValue}
              setInputValue={setInputValue}
              status={status}
              isRecording={isRecording}
              onSend={handleSend}
              onToggleVoice={toggleVoice}
              partialTranscription={partialTranscription}
            />
          </div>
        )}
      </div>
    </div>
  );
};

export default App;
