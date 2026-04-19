import React, { useState, useEffect, useRef } from 'react';
import './styles/index.css';
import NeuralSphere from './components/NeuralSphere';
import ChatPanel from './components/ChatPanel';
import TitleBar from './components/TitleBar';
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

  useEffect(() => {
    // Initialize WebSocket
    ws.current = new WebSocket('ws://localhost:8000/ws');

    ws.current.onmessage = (event) => {
      const data = JSON.parse(event.data);
      if (data.type === 'status') {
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


    ws.current.onclose = () => setStatus('IDLE');
    return () => ws.current?.close();
  }, []);

  const handleSend = () => {
    if (!inputValue.trim() || !ws.current) return;
    const userMessage: Message = { role: 'user', content: inputValue, id: Date.now().toString() };
    setMessages(prev => [...prev, userMessage]);
    ws.current.send(JSON.stringify({ prompt: inputValue }));
    setInputValue('');
    setStatus('THINKING');
  };

  const toggleVoice = () => {
    if (!ws.current) return;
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
