import React from 'react';
import { AlertCircle, Check, Circle } from 'lucide-react';
import { PASSWORD_MAX_LENGTH, PASSWORD_MIN_LENGTH, checkPassword, passwordStrength } from '../../utils/password';

const SEGMENT_TONES = ['', 'bg-poor', 'bg-fair', 'bg-good', 'bg-good'];

function Rule({ state, children }) {
  const tone = state === 'ok' ? 'text-good' : state === 'bad' ? 'text-poor' : 'text-mute';
  const Icon = state === 'ok' ? Check : state === 'bad' ? AlertCircle : Circle;
  return (
    <li className={`flex items-center gap-1.5 ${tone}`}>
      <Icon className="w-3.5 h-3.5 flex-shrink-0" aria-hidden="true" />
      <span>{children}</span>
    </li>
  );
}

/**
 * Live feedback under a "create password" field: the rules the server enforces, ticking off as they are met,
 * plus a strength guide. Rules that aren't met yet stay neutral while typing; only a too-long password is an error.
 */
function PasswordChecklist({ password, id }) {
  const { longEnough, shortEnough } = checkPassword(password);
  const { score, label } = passwordStrength(password);

  return (
    <div id={id} className="space-y-2 text-sm">
      <ul className="space-y-1">
        <Rule state={longEnough ? 'ok' : 'idle'}>At least {PASSWORD_MIN_LENGTH} characters</Rule>
        <Rule state={shortEnough ? (password ? 'ok' : 'idle') : 'bad'}>
          {shortEnough ? `No more than ${PASSWORD_MAX_LENGTH} characters` : `Too long (max ${PASSWORD_MAX_LENGTH} characters)`}
        </Rule>
      </ul>

      {password && (
        <div className="flex items-center gap-2" aria-live="polite">
          <div className="flex gap-1 flex-1" aria-hidden="true">
            {[1, 2, 3, 4].map((segment) => (
              <span
                key={segment}
                className={`h-1.5 flex-1 rounded-full ${segment <= score ? SEGMENT_TONES[score] : 'bg-ground'}`}
              />
            ))}
          </div>
          <span className="text-ink/90 w-16 text-right">{label}</span>
        </div>
      )}
    </div>
  );
}

export default PasswordChecklist;
