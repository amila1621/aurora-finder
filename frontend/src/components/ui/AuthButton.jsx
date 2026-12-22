import React from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';

/** Header "Log in" when signed out; email and "Log out" when signed in. */
function AuthButton() {
  const { token, email, logout, initializing } = useAuth();

  // Avoid flashing "Log in" while a stored token is still being validated on load.
  if (initializing) return null;
  if (!token) return <Link to="/login" className="btn whitespace-nowrap">Log in</Link>;

  return (
    <div className="flex items-center gap-3">
      {email && <span className="hidden max-w-[160px] truncate text-sm text-mute lg:inline" title={email}>{email}</span>}
      <button type="button" onClick={logout} className="btn-quiet whitespace-nowrap">Log out</button>
    </div>
  );
}

export default AuthButton;
