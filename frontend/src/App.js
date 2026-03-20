import React, { useState, useRef, useEffect, useCallback } from 'react';
import { v4 as uuidv4 } from 'uuid';
import ReactMarkdown from 'react-markdown';
import './App.css';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

const SESSION_ID = uuidv4();

const CRM_LABELS = {
  width_profile: { label: 'Width Profile', icon: '📐', color: '#C8A96E' },
  gender: { label: 'Gender', icon: '👤', color: '#8BAF9A' },
  category_preference: { label: 'Category', icon: '👟', color: '#9B7FA8' },
  brand_affinity: { label: 'Brand', icon: '⭐', color: '#7FA8C4' },
  use_case: { label: 'Use Case', icon: '🎯', color: '#C47F7F' },
  budget_tier: { label: 'Budget', icon: '💷', color: '#7FC4A3' },
  purchase_intent: { label: 'Intent', icon: '🛒', color: '#C4A77F' },
  medical_needs: { label: 'Medical', icon: '🏥', color: '#A8C47F' },
};

const BUDGET_DISPLAY = {
  under_70: 'Under £70',
  '70_to_120': '£70–£120',
  '120_plus': '£120+',
};

const INTENT_DISPLAY = {
  browsing: 'Browsing',
  considering: 'Considering',
  ready_to_buy: '🔥 Ready to Buy',
};

const QUICK_STARTERS = [
  "I have bunions and struggle with standard width shoes",
  "I need waterproof walking shoes in 4E",
  "Compare the New Balance 574 vs 624 — which suits diabetic feet?",
  "Where's my order? ID: WS-10042",
  "Do you offer Klarna?",
  "I'd like a free catalogue please",
];

function TypingIndicator() {
  return (
    <div className="message assistant">
      <div className="avatar">W</div>
      <div className="bubble typing">
        <span></span><span></span><span></span>
      </div>
    </div>
  );
}

function Message({ msg }) {
  const isUser = msg.role === 'user';

  return (
    <div className={`message ${isUser ? 'user' : 'assistant'}`}>
      {!isUser && <div className="avatar">W</div>}
      <div className="bubble">
        {isUser ? (
          <span>{msg.content}</span>
        ) : (
          <ReactMarkdown
            components={{
              a: ({ href, children }) => (
                <a href={href} target="_blank" rel="noreferrer" className="checkout-link">
                  {children} →
                </a>
              ),
            }}
          >
            {msg.content}
          </ReactMarkdown>
        )}
      </div>
      {isUser && <div className="avatar user-av">You</div>}
    </div>
  );
}

function CRMPanel({ tags }) {
  const hasData = Object.keys(tags).length > 0;

  return (
    <aside className="crm-panel">
      <div className="crm-header">
        <div className="crm-title-row">
          <span className="crm-dot"></span>
          <h3>Customer Profile</h3>
        </div>
        <p className="crm-subtitle">CRM tags written in real-time</p>
      </div>

      <div className="crm-body">
        {!hasData ? (
          <div className="crm-empty">
            <div className="crm-empty-icon">◎</div>
            <p>Profile builds as the conversation progresses</p>
            <p className="crm-empty-hint">Try asking about shoe widths or your foot conditions</p>
          </div>
        ) : (
          <div className="crm-tags">
            {Object.entries(tags).map(([key, value]) => {
              const meta = CRM_LABELS[key] || { label: key, icon: '•', color: '#999' };
              const display =
                key === 'budget_tier' ? BUDGET_DISPLAY[value] || value :
                key === 'purchase_intent' ? INTENT_DISPLAY[value] || value :
                value;
              return (
                <div key={key} className="crm-tag" style={{ borderLeft: `3px solid ${meta.color}` }}>
                  <div className="crm-tag-meta">
                    <span className="crm-tag-icon">{meta.icon}</span>
                    <span className="crm-tag-label">{meta.label}</span>
                  </div>
                  <span className="crm-tag-value">{display}</span>
                </div>
              );
            })}
          </div>
        )}
      </div>

      <div className="crm-footer">
        <div className="crm-footer-item">
          <span>Shopify Integration</span>
          <span className="crm-badge green">Live</span>
        </div>
        <div className="crm-footer-item">
          <span>Email Automation</span>
          <span className="crm-badge amber">Ready</span>
        </div>
        <div className="crm-footer-item">
          <span>Retargeting</span>
          <span className="crm-badge amber">Ready</span>
        </div>
      </div>
    </aside>
  );
}

export default function App() {
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content: "Hello! I'm the WideStep AI advisor. Whether you need help finding the right width, comparing brands, or tracking an order — I'm here. What can I help you with today?",
    },
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [crmTags, setCrmTags] = useState({});
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const bottomRef = useRef(null);
  const inputRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  const sendMessage = useCallback(async (text) => {
    const userText = text || input.trim();
    if (!userText || loading) return;
    setInput('');

    const newMessages = [...messages, { role: 'user', content: userText }];
    setMessages(newMessages);
    setLoading(true);

    const history = newMessages.slice(0, -1).map(m => ({ role: m.role, content: m.content }));

    try {
      const res = await fetch(`${API_URL}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          session_id: SESSION_ID,
          message: userText,
          history,
        }),
      });
      const data = await res.json();
      setMessages(prev => [...prev, { role: 'assistant', content: data.reply }]);
      setCrmTags(data.crm_tags || {});
    } catch {
      setMessages(prev => [...prev, { role: 'assistant', content: "Sorry, I'm having trouble connecting. Please try again." }]);
    } finally {
      setLoading(false);
      inputRef.current?.focus();
    }
  }, [messages, input, loading]);

  const handleKey = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  return (
    <div className="app">
      {/* Header */}
      <header className="header">
        <div className="header-left">
          <div className="logo">
            <span className="logo-mark">W</span>
            <div>
              <span className="logo-name">WideStep</span>
              <span className="logo-tag">AI Fitting Advisor</span>
            </div>
          </div>
        </div>
        <div className="header-right">
          <span className="status-pill">
            <span className="status-dot"></span>
            AI Online
          </span>
          <button className="toggle-panel" onClick={() => setSidebarOpen(p => !p)}>
            {sidebarOpen ? 'Hide CRM Panel' : 'Show CRM Panel'}
          </button>
        </div>
      </header>

      <div className={`layout ${sidebarOpen ? 'with-panel' : ''}`}>
        {/* Chat Area */}
        <main className="chat-area">
          <div className="messages">
            {messages.map((m, i) => <Message key={i} msg={m} />)}
            {loading && <TypingIndicator />}
            <div ref={bottomRef} />
          </div>

          {/* Quick starters (only show at start) */}
          {messages.length === 1 && (
            <div className="quick-starters">
              <p className="qs-label">Try asking:</p>
              <div className="qs-list">
                {QUICK_STARTERS.map((q, i) => (
                  <button key={i} className="qs-btn" onClick={() => sendMessage(q)}>
                    {q}
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Input */}
          <div className="input-row">
            <textarea
              ref={inputRef}
              className="input-box"
              placeholder="Ask about widths, products, your order..."
              value={input}
              onChange={e => setInput(e.target.value)}
              onKeyDown={handleKey}
              rows={1}
              disabled={loading}
            />
            <button
              className={`send-btn ${loading ? 'loading' : ''}`}
              onClick={() => sendMessage()}
              disabled={loading || !input.trim()}
            >
              {loading ? '...' : '↑'}
            </button>
          </div>
          <p className="input-hint">Press Enter to send · Shift+Enter for new line</p>
        </main>

        {/* CRM Panel */}
        {sidebarOpen && <CRMPanel tags={crmTags} />}
      </div>
    </div>
  );
}
