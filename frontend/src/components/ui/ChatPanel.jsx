import React, { useState, useRef, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { postChatMessage } from '../../services/apiClient';
import { FREE_QUESTIONS_PER_DAY } from '../../config/passes';
import { Card } from './Card';

const SUGGESTIONS = ['Is it worth driving north tonight?', 'Where is it darkest near here?', 'What makes an aurora visible?'];

/**
 * AI chat: POSTs to /api/ai/chat via apiClient (a server-side Claude proxy).
 *
 * `location` (`{ place }` or `{ lat, lon }`, null for the default) is what the dashboard is currently
 * showing, so answers are about the viewer's location and not always the default one.
 *
 * `metered` viewers (no pass; the premium preview doesn't lift this) get a daily allowance: the reply carries
 * `remaining`, and a 429 means it is used up.
 */
function ChatPanel({ location = null, metered = false }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const [error, setError] = useState(null);
  const [limitReached, setLimitReached] = useState(false);
  const [remaining, setRemaining] = useState(null);
  const scrollRef = useRef(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: 'smooth' });
  }, [messages, sending]);

  const send = async (text) => {
    const trimmed = text.trim();
    if (!trimmed || sending || limitReached) return;

    setMessages((prev) => [...prev, { role: 'user', text: trimmed }]);
    setInput('');
    setSending(true);
    setError(null);

    try {
      const res = await postChatMessage(trimmed, location);
      setRemaining(res?.remaining ?? null);
      setMessages((prev) => [...prev, { role: 'assistant', text: res?.reply || 'No answer came back. Try asking again.' }]);
    } catch (err) {
      if (err.status === 429) {
        setLimitReached(true);
        setRemaining(0);
        setError(err.message);
      } else {
        setError('Questions are not working right now. Try again in a moment.');
      }
    } finally {
      setSending(false);
    }
  };

  const sub =
    remaining !== null
      ? `${remaining} free question${remaining === 1 ? '' : 's'} left today.`
      : metered
        ? `${FREE_QUESTIONS_PER_DAY} free questions a day. Unlimited with a pass.`
        : 'AI answers from the live readings on this page.';

  return (
    <Card title="Ask about tonight" sub={sub}>
      {messages.length === 0 ? (
        <div className="flex flex-col gap-2">
          {SUGGESTIONS.map((question) => (
            <button key={question} type="button" onClick={() => send(question)} className="btn-quiet justify-start text-left font-medium">
              {question}
            </button>
          ))}
        </div>
      ) : (
        <div ref={scrollRef} className="max-h-80 min-h-[10rem] flex-1 space-y-3 overflow-y-auto" tabIndex={0} role="log" aria-label="Conversation">
          {messages.map((m, i) => (
            <p
              key={i}
              className={`whitespace-pre-wrap text-[15px] leading-normal ${m.role === 'user' ? 'rounded-md border border-line bg-ground px-3 py-2 font-semibold' : ''}`}
            >
              {m.text}
            </p>
          ))}
          {sending && <p className="text-sm text-mute">Thinking...</p>}
        </div>
      )}

      {error && <p role="alert" className="text-sm text-poor">{error}</p>}

      {limitReached ? (
        <Link to="/pricing" className="btn mt-auto">Get a pass for unlimited questions</Link>
      ) : (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            send(input);
          }}
          className="mt-auto flex gap-2"
        >
          <input
            aria-label="Ask the aurora assistant"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Type a question"
            className="field min-w-0 flex-1"
            disabled={sending}
          />
          <button type="submit" disabled={sending || !input.trim()} className="btn">Ask</button>
        </form>
      )}
    </Card>
  );
}

export default ChatPanel;
