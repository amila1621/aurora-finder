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
        className="flex items-center gap-1 text-[11px] font-medium text-gray-300 hover:text-purple-300 transition-colors"
        title="Log in to your account"
      >
        <LogIn className="w-3.5 h-3.5" />
        <span className="hidden sm:inline">Log in</span>
      </Link>
    );
  }

  return (
    <div className="flex items-center gap-2">
      {email && (
        <span className="hidden sm:inline max-w-[160px] truncate text-[11px] text-gray-400" title={email}>
          {email}
        </span>
      )}
      <button
        type="button"
        onClick={logout}
        className="flex items-center gap-1 text-[11px] font-medium text-gray-300 hover:text-purple-300 transition-colors"
        title="Log out"
      >
        <LogOut className="w-3.5 h-3.5" />
        <span className="hidden sm:inline">Log out</span>
      </button>
    </div>
  );
}

export default AuthButton;
