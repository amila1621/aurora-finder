import React from 'react';

/** Full-screen loading state shown until the first DashboardSnapshot arrives. */
function LoadingScreen({ message = 'Connecting to Aurora Finder...' }) {
  return (
    <div className="flex min-h-screen items-center justify-center bg-ground">
      <p role="status" className="text-mute">{message}</p>
    </div>
  );
}

export default LoadingScreen;
