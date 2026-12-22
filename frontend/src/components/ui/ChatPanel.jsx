import React, { useState, useRef, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { Send, Sparkles, Loader2, AlertCircle } from 'lucide-react';
import { postChatMessage } from '../../services/apiClient';

/**
 * AI chat panel — POSTs to /api/ai/chat via apiClient (a server-side Claude
 * proxy). This fixes the old project's AIChatPanel, which called the
 * Anthropic API directly from the browser with no key and never worked.
 *
 * `location` (`{ place }` or `{ lat, lon }`, null for the default) is what the dashboard is currently
 * showing, so answers are about the viewer's location and not always the default one.
 *
 * Free users get a daily message allowance (the reply carries `remaining`; a 429 means it is
 * used up). Pass holders get `remaining: null` and no limit.
 */
function ChatPanel({ embedded = false, location = null }) {
  const [messages, setMessages] = useState([
    { role: 'assistant', text: "Ask me about tonight's aurora conditions, the forecast, or what to expect." },
  ]);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const [error, setError] = useState(null);
  const [limitReached, setLimitReached] = useState(false);
  const [remaining, setRemaining] = useState(null);
  const scrollRef = useRef(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: 'smooth' });
  }, [messages, sending]);

  const handleSend = async (e) => {
    e.preventDefault();
    const trimmed = input.trim();
    if (!trimmed || sending) return;

    setMessages((prev) => [...prev, { role: 'user', text: trimmed }]);
    setInput('');
    setSending(true);
    setError(null);

    try {
      const res = await postChatMessage(trimmed, location);
      setRemaining(res?.remaining ?? null);
      setMessages((prev) => [...prev, { role: 'assistant', text: res?.reply || "I couldn't come up with a reply — try asking again." }]);
    } catch (err) {
      if (err.status === 429) {
        setLimitReached(true);
        setRemaining(0);
        setError(err.message);
      } else {
        setError('The AI assistant is unavailable right now. Try again in a moment.');
      }
    } finally {
      setSending(false);
    }
  };

  return (
    <div className={`flex flex-col ${embedded ? 'h-80' : 'h-96'} bg-slate-900/60 rounded-xl overflow-hidden border border-purple-500/35`}>
      <div ref={scrollRef} className="flex-1 overflow-y-auto p-4 space-y-3">
        {messages.map((m, i) => (
          <div key={i} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            <div
              className={`max-w-[85%] rounded-xl px-3 py-2 text-sm leading-relaxed ${
                m.role === 'user' ? 'bg-purple-600/40 text-white' : 'bg-slate-800/70 text-gray-200'
              }`}
            >
              {m.text}
            </div>
          </div>
        ))}
        {sending && (
          <div className="flex justify-start">
            <div className="bg-slate-800/70 rounded-xl px-3 py-2 flex items-center gap-2 text-xs text-gray-300">
              <Loader2 className="w-3.5 h-3.5 animate-spin" /> Thinking...
            </div>
          </div>
        )}
        {error && (
          <div className="flex items-center gap-2 text-xs text-red-300 bg-red-500/20 border border-red-500/45 rounded-lg px-3 py-2">
            <AlertCircle className="w-3.5 h-3.5 flex-shrink-0" /> {error}
          </div>
        )}
        {limitReached && (
          <Link
            to="/pricing"
            className="block text-center text-xs font-semibold text-white bg-purple-600 hover:bg-purple-500 rounded-lg px-3 py-2 transition-colors"
          >
            See passes — unlimited chat
          </Link>
        )}
      </div>

      {remaining !== null && !limitReached && (
        <p className="px-4 py-1.5 text-[11px] text-gray-400 border-t border-purple-500/35 bg-slate-900/60">
          {remaining} free message{remaining === 1 ? '' : 's'} left today.{' '}
          <Link to="/pricing" className="text-purple-300 hover:text-purple-200 underline">
            Get unlimited with a pass
          </Link>
        </p>
      )}

      <form onSubmit={handleSend} className="flex items-center gap-2 p-3 border-t border-purple-500/35 bg-slate-900/60">
        <Sparkles className="w-4 h-4 text-purple-400 flex-shrink-0" />
        <label htmlFor="ai-chat-input" className="sr-only">Ask the aurora assistant</label>
        <input
          id="ai-chat-input"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about tonight's aurora conditions..."
          className="flex-1 min-w-0 bg-slate-800/60 rounded-lg px-3 py-2 text-sm text-white placeholder-gray-500 border border-slate-700 focus:outline-none focus-visible:ring-2 focus-visible:ring-purple-500"
          disabled={sending || limitReached}
        />
        <button
          type="submit"
          disabled={sending || limitReached || !input.trim()}
          className="p-2 rounded-lg bg-purple-600 hover:bg-purple-500 disabled:opacity-40 disabled:cursor-not-allowed transition-colors min-h-[40px] min-w-[40px] flex items-center justify-center focus:outline-none focus-visible:ring-2 focus-visible:ring-purple-400"
          aria-label="Send message"
        >
          <Send className="w-4 h-4 text-white" />
        </button>
      </form>
    </div>
  );
}

export default ChatPanel;
