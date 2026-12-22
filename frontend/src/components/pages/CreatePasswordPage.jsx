import React, { useEffect, useRef, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { Loader2, KeyRound, CheckCircle2, Mail } from 'lucide-react';
import { getSessionStatus } from '../../services/apiClient';
import { useAuth } from '../../context/AuthContext';
import PasswordInput from '../ui/PasswordInput';
import PasswordChecklist from '../ui/PasswordChecklist';
import { checkPassword, emailFromSignupToken } from '../../utils/password';

const POLL_INTERVAL_MS = 1500;
const MAX_POLLS = 10;

/**
 * Landing page for two entry points:
 *  - Stripe Checkout's success_url (`?session_id=...`), described below.
 *  - An admin-issued comped-premium link (`#token=<signup token>`): the token is already in hand,
 *    so skip the polling and show the form. It's in the URL fragment (never sent to the server or
 *    in Referer headers) and is scrubbed from the address bar as soon as it's read.
 *
 * Stripe flow: The webhook that actually creates the
 * account/entitlement runs async, server-to-server, so this page can load before that
 * webhook has landed — it polls GET /api/billing/session-status until the entitlement
 * shows up (or times out), then shows the "create your password" form.
 */
function CreatePasswordPage() {
  const [searchParams] = useSearchParams();
  const sessionId = searchParams.get('session_id');
  const navigate = useNavigate();
  const { setPasswordAndLogin } = useAuth();

  // Read once, at first render: the effect below scrubs the fragment, and StrictMode runs effects twice.
  const [fragmentToken] = useState(() => new URLSearchParams(window.location.hash.replace(/^#/, '')).get('token'));

  const [status, setStatus] = useState(fragmentToken ? 'ready' : 'pending'); // 'pending' | 'ready' | 'already' | 'error'
  const [signupToken, setSignupToken] = useState(fragmentToken);
  const [password, setPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);
  const pollsRef = useRef(0);
  const accountEmail = emailFromSignupToken(signupToken);
  const { valid: passwordValid } = checkPassword(password);

  useEffect(() => {
    if (fragmentToken) {
      window.history.replaceState(null, '', window.location.pathname + window.location.search);
      return undefined;
    }

    if (!sessionId) {
      setStatus('error');
      setError('Missing checkout session — please start from the pricing page.');
      return;
    }

    let cancelled = false;
    let timer = null;

    const poll = async () => {
      try {
        const result = await getSessionStatus(sessionId);
        if (cancelled) return;

        if (result.status === 'ready') {
          if (result.already_has_password) {
            setStatus('already');
          } else {
            setSignupToken(result.signup_token);
            setStatus('ready');
          }
          return;
        }

        pollsRef.current += 1;
        if (pollsRef.current >= MAX_POLLS) {
          setStatus('error');
          setError('This is taking longer than expected — please refresh in a moment.');
          return;
        }
        timer = setTimeout(poll, POLL_INTERVAL_MS);
      } catch (err) {
        if (cancelled) return;
        setStatus('error');
        setError(err.message || 'Could not confirm payment.');
      }
    };

    poll();
    return () => {
      cancelled = true;
      if (timer) clearTimeout(timer);
    };
  }, [sessionId, fragmentToken]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!passwordValid) return;
    setError(null);
    setSubmitting(true);
    try {
      await setPasswordAndLogin(signupToken, password);
      navigate('/');
    } catch (err) {
      setError(err.message || 'Could not set your password.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-ground flex items-center justify-center px-4">
      <div className="w-full max-w-sm bg-card border border-line rounded-[10px] p-6 space-y-5 text-center">
        {status === 'pending' && (
          <>
            <Loader2 className="w-8 h-8 text-mute animate-spin mx-auto" />
            <p className="text-sm text-ink/90">Confirming your payment...</p>
          </>
        )}

        {status === 'ready' && (
          <>
            <KeyRound className="w-8 h-8 text-mute mx-auto" />
            <h1 className="text-lg font-bold text-ink">Create your password</h1>
            <form onSubmit={handleSubmit} className="space-y-4 text-left">
              {accountEmail && (
                <div>
                  <label htmlFor="account-email" className="block text-sm text-mute mb-1">
                    This password is for
                  </label>
                  <div className="relative">
                    <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-mute" aria-hidden="true" />
                    {/* Read-only, but a real username field so password managers save the password against this email. */}
                    <input
                      id="account-email"
                      name="email"
                      type="email"
                      value={accountEmail}
                      readOnly
                      autoComplete="username"
                      className="w-full bg-ground border border-line rounded-lg pl-9 pr-3 py-2.5 text-sm text-ink/90 "
                    />
                  </div>
                </div>
              )}

              <div className="space-y-2">
                <label htmlFor="new-password" className="block text-sm text-mute">
                  Password
                </label>
                <PasswordInput
                  id="new-password"
                  name="password"
                  required
                  autoFocus
                  autoComplete="new-password"
                  placeholder="Choose a password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  aria-describedby="password-rules"
                />
                <PasswordChecklist id="password-rules" password={password} />
              </div>

              {error && (
                <p role="alert" className="text-sm text-poor">
                  {error}
                </p>
              )}
              <button
                type="submit"
                disabled={submitting || !passwordValid}
                className="w-full flex items-center justify-center gap-2 bg-ink hover:bg-white disabled:opacity-50 disabled:cursor-not-allowed text-ground text-sm font-semibold rounded-lg py-2.5 transition-colors"
              >
                {submitting && <Loader2 className="w-4 h-4 animate-spin" />}
                Set password &amp; continue
              </button>
            </form>
          </>
        )}

        {status === 'already' && (
          <>
            <CheckCircle2 className="w-8 h-8 text-good mx-auto" />
            <p className="text-sm text-ink/90">This account is already set up.</p>
            <Link to="/login" className="inline-block text-sm text-ink hover:text-ink underline">
              Log in
            </Link>
          </>
        )}

        {status === 'error' && (
          <>
            <p className="text-sm text-poor">{error}</p>
            <Link to="/pricing" className="inline-block text-sm text-ink hover:text-ink underline">
              Back to passes
            </Link>
          </>
        )}
      </div>
    </div>
  );
}

export default CreatePasswordPage;
