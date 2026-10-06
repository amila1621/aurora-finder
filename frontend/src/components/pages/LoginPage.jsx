import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Activity, LogIn, Loader2 } from 'lucide-react';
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
    <div className="min-h-screen bg-gradient-to-br from-slate-950 via-purple-950 to-slate-950 flex flex-col items-center justify-center px-4">
      <div className="w-full max-w-sm bg-slate-900/80 backdrop-blur-md border border-purple-500/35 rounded-2xl p-6 space-y-5">
        <div className="flex items-center justify-center gap-2">
          <Activity className="w-6 h-6 text-green-400" />
          <span className="text-lg font-bold bg-gradient-to-r from-green-400 to-purple-400 bg-clip-text text-transparent">
            Aurora Finder
          </span>
        </div>
        <h1 className="text-xl font-bold text-white text-center">Log in</h1>

        <form onSubmit={handleSubmit} className="space-y-3">
          <div>
            <label className="block text-xs text-gray-300 mb-1" htmlFor="login-email">
              Email
            </label>
            <input
              id="login-email"
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full bg-slate-800/70 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-purple-500"
            />
          </div>
          <div>
            <label className="block text-xs text-gray-300 mb-1" htmlFor="login-password">
              Password
            </label>
            <input
              id="login-password"
              type="password"
              required
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full bg-slate-800/70 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-purple-500"
            />
          </div>

          {error && <p className="text-xs text-red-400">{error}</p>}

          <button
            type="submit"
            disabled={submitting}
            className="w-full flex items-center justify-center gap-2 bg-purple-600 hover:bg-purple-500 disabled:opacity-60 text-white text-sm font-semibold rounded-lg py-2.5 transition-colors"
          >
            {submitting ? <Loader2 className="w-4 h-4 animate-spin" /> : <LogIn className="w-4 h-4" />}
            Log in
          </button>
        </form>

        <p className="text-xs text-gray-400 text-center">
          No pass yet?{' '}
          <Link to="/pricing" className="text-purple-300 hover:text-purple-200 underline">
            See passes
          </Link>
        </p>
        <p className="text-xs text-center">
          <Link to="/" className="text-gray-500 hover:text-gray-400">
            &larr; Back to dashboard
          </Link>
        </p>
      </div>
      <Footer />
    </div>
  );
}

export default LoginPage;
