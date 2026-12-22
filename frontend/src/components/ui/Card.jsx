import React from 'react';
import { Link } from 'react-router-dom';
import { Lock } from 'lucide-react';
import { TONE_BG, TONE_TEXT } from '../../utils/conditions';

/** The one card shell every widget uses. */
export function Card({ title, sub, className = '', children }) {
  return (
    <section className={`flex h-full min-w-0 flex-col gap-4 rounded-[10px] border border-line bg-card p-4 sm:p-5 ${className}`}>
      {title && (
        <div>
          <h2 className="text-lg font-bold leading-tight">{title}</h2>
          {sub && <p className="mt-1 text-sm text-mute">{sub}</p>}
        </div>
      )}
      {children}
    </section>
  );
}

export function Rows({ children }) {
  return <dl className="-my-2 divide-y divide-line">{children}</dl>;
}

/** Label left, value right. `tone` colours the value, so pass it only for viewing conditions. */
export function Row({ label, note, tone = 'none', children }) {
  return (
    <div className="flex items-baseline justify-between gap-4 py-2.5">
      <dt className="min-w-0 text-[15px]">
        {label}
        {note && <span className="block text-[13px] text-mute">{note}</span>}
      </dt>
      <dd className={`whitespace-nowrap text-right font-semibold ${TONE_TEXT[tone]}`}>{children}</dd>
    </div>
  );
}

/** A segmented bar with the current step raised. `tones` gives each segment's colour once reached. */
export function ScaleBar({ tones, current, left, right }) {
  return (
    <div>
      <div className="flex h-3.5 items-center gap-1" aria-hidden="true">
        {tones.map((tone, i) => (
          <span key={i} className={`flex-1 rounded-sm ${i === current ? 'h-3.5' : 'h-2'} ${i <= current ? TONE_BG[tone] : 'bg-off'}`} />
        ))}
      </div>
      <div className="mt-1.5 flex justify-between text-[13px] text-mute">
        <span>{left}</span>
        <span>{right}</span>
      </div>
    </div>
  );
}

/** Stands in for a premium value: always says what the pass shows, never just "locked". */
export function PassLink({ children = 'See with a pass', className = '' }) {
  return (
    <Link to="/pricing" className={`link inline-flex min-h-[44px] items-center gap-1.5 text-[15px] ${className}`}>
      <Lock className="h-3.5 w-3.5 flex-shrink-0" aria-hidden="true" />
      {children}
    </Link>
  );
}
