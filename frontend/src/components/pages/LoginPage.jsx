import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { LogIn, Loader2 } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import Footer from '../ui/Footer';

function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await login(email, password);
      navigate('/');
    } catch (err) {
      setError(err.message || 'Login failed.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-ground flex flex-col items-center justify-center px-4">
      <div className="w-full max-w-sm bg-card border border-line rounded-[10px] p-6 space-y-5">
        <div className="flex items-center justify-center gap-2">
          <span className="text-lg font-bold text-ink">
            Aurora Finder
          </span>
        </div>
        <h1 className="text-xl font-bold text-ink text-center">Log in</h1>

        <form onSubmit={handleSubmit} className="space-y-3">
          <div>
            <label className="block text-sm text-ink/90 mb-1" htmlFor="login-email">
              Email
            </label>
            <input
              id="login-email"
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full bg-ground border border-line rounded-lg px-3 py-2 text-sm text-ink "
            />
          </div>
          <div>
            <label className="block text-sm text-ink/90 mb-1" htmlFor="login-password">
              Password
            </label>
            <input
              id="login-password"
              type="password"
              required
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full bg-ground border border-line rounded-lg px-3 py-2 text-sm text-ink "
            />
          </div>

          {error && <p className="text-sm text-poor">{error}</p>}

          <button
            type="submit"
            disabled={submitting}
            className="w-full flex items-center justify-center gap-2 bg-ink hover:bg-white disabled:opacity-60 text-ground text-sm font-semibold rounded-lg py-2.5 transition-colors"
          >
            {submitting ? <Loader2 className="w-4 h-4 animate-spin" /> : <LogIn className="w-4 h-4" />}
            Log in
          </button>
        </form>

        <p className="text-sm text-mute text-center">
          No pass yet?{' '}
          <Link to="/pricing" className="text-ink hover:text-ink underline">
            See passes
          </Link>
        </p>
        <p className="text-sm text-center">
          <Link to="/" className="text-mute hover:text-ink">
            &larr; Back to dashboard
          </Link>
        </p>
      </div>
      <Footer />
    </div>
  );
}

export default LoginPage;
