import React from 'react';
import { formatClockTime } from './format';

/** Whether the readings are live, and when they were taken. Phones only see it when something is wrong. */
function ConnectionStatus({ connected, usingFallback, updatedAt }) {
  const state = connected ? 'Live' : usingFallback ? 'Reconnecting' : 'Offline';
  return (
    <p role="status" className={`text-sm text-mute ${connected ? 'hidden sm:block' : 'w-full sm:w-auto'}`}>
      {state}, updated {formatClockTime(updatedAt)}
    </p>
  );
}

export default ConnectionStatus;
