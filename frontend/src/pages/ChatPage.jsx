import React, { useEffect, useState } from 'react';
import { Copy, Plus, Send } from 'lucide-react';
import { apiRequest } from '../api/client';
import { useAuth } from '../context/AuthContext';

export default function ChatPage() {
  const { user } = useAuth();
  const [conversations, setConversations] = useState([]);
  const [activeId, setActiveId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const loadConversations = () => apiRequest('/chat/conversations').then(setConversations).catch(() => {});

  useEffect(() => {
    loadConversations();
  }, []);

  const selectConversation = async (id) => {
    setActiveId(id);
    const msgs = await apiRequest(`/chat/conversations/${id}/messages`);
    setMessages(msgs);
  };

  const send = async (e) => {
    e.preventDefault();
    if (!input.trim() || busy) return;
    setError('');
    const prompt = input.trim();
    setInput('');
    setMessages((prev) => [...prev, { id: Date.now(), role: 'user', content: prompt }]);
    setBusy(true);
    try {
      const res = await apiRequest('/chat/send', {
        method: 'POST',
        body: { conversation_id: activeId, message: prompt, model_name: user?.preferred_model },
      });
      setActiveId(res.conversation_id);
      setMessages((prev) => [...prev, { id: Date.now() + 1, role: 'assistant', content: res.reply }]);
      loadConversations();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-4 gap-4 h-[calc(100vh-12rem)]">
      <div className="glass-card rounded-2xl p-4 flex flex-col">
        <button
          onClick={() => { setActiveId(null); setMessages([]); setError(''); }}
          className="w-full py-2.5 px-3 rounded-xl bg-gradient-to-r from-violet-600 to-blue-600 text-xs font-semibold flex items-center justify-center gap-2 mb-4"
        >
          <Plus className="w-4 h-4" /> New Study Chat
        </button>
        <div className="flex-1 overflow-y-auto space-y-1.5">
          {conversations.map((c) => (
            <button
              key={c.id}
              onClick={() => selectConversation(c.id)}
              className={`w-full text-left px-3 py-2 rounded-xl text-xs truncate transition ${
                activeId === c.id ? 'bg-violet-600/30 text-white border border-violet-500/40' : 'text-slate-400 hover:bg-white/5'
              }`}
            >
              {c.title}
            </button>
          ))}
        </div>
      </div>

      <div className="lg:col-span-3 glass-card rounded-2xl p-5 flex flex-col">
        {error && (
          <div className="mb-3 p-3 rounded-xl bg-rose-500/15 border border-rose-500/40 text-xs text-rose-300">
            {error}
          </div>
        )}
        <div className="flex-1 overflow-y-auto space-y-4 pr-1">
          {messages.length === 0 && (
            <div className="h-full flex items-center justify-center text-center text-slate-400 text-sm">
              Ask any question — answered 100% locally via Ollama ({user?.preferred_model}).
            </div>
          )}
          {messages.map((m) => (
            <div key={m.id} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div className={`max-w-[80%] rounded-2xl px-4 py-3 text-sm whitespace-pre-wrap ${
                m.role === 'user' ? 'bg-violet-600 text-white' : 'bg-[#0b1128] border border-slate-800 text-slate-200'
              }`}>
                <div>{m.content}</div>
                {m.role === 'assistant' && (
                  <button
                    onClick={() => navigator.clipboard.writeText(m.content)}
                    className="mt-2 inline-flex items-center gap-1 text-[11px] text-slate-400 hover:text-white"
                  >
                    <Copy className="w-3 h-3" /> Copy
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>

        <form onSubmit={send} className="mt-4 flex gap-2">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask your local AI tutor..."
            className="flex-1 px-4 py-3 rounded-xl bg-[#090e22] border border-slate-700 text-sm focus:border-violet-500 focus:outline-none"
          />
          <button
            type="submit"
            disabled={busy}
            className="px-5 py-3 rounded-xl bg-gradient-to-r from-violet-600 to-blue-600 text-sm font-semibold flex items-center gap-2"
          >
            <Send className="w-4 h-4" />
            {busy ? '...' : 'Send'}
          </button>
        </form>
      </div>
    </div>
  );
}
