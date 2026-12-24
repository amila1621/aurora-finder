import React from 'react';
import { Link } from 'react-router-dom';
import { LogIn, LogOut } from 'lucide-react';

import { useAuth } from '../../context/AuthContext';

/** Header "Log in" link when signed out; email + "Log out" button when signed in. */
function AuthButton() {
  const { token, email, logout, initializing } = useAuth();

  // Avoid flashing "Log in" while a stored token is still being validated on load.
  if (initializing) return null;

  if (!token) {
    return (
      <Link
        to="/login"
        className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold text-white bg-purple-600 hover:bg-purple-500 border border-purple-400/60 shadow-sm transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-purple-300"
        title="Log in to your account"
      >
        <LogIn className="w-4 h-4" />
        <span className="hidden sm:inline">Log in</span>
      </Link>
    );
  }

  return (
    <div className="flex items-center gap-2">
      {email && (
        <span className="hidden sm:inline max-w-[160px] truncate text-xs text-gray-300" title={email}>
          {email}
        </span>
      )}
      <button
        type="button"
        onClick={logout}
        className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold text-white bg-slate-700/80 hover:bg-red-600/80 border border-slate-500 hover:border-red-400 shadow-sm transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-red-300"
        title="Log out"
      >
        <LogOut className="w-4 h-4" />
        <span className="hidden sm:inline">Log out</span>
      </button>
    </div>
  );
}

export default AuthButton;
