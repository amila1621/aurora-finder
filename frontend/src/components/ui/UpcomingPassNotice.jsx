import React, { useState } from 'react';
import { CalendarDays, Loader2 } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { postChangePassStartDate } from '../../services/apiClient';
import { finnishDateOf, formatPassTime, latestStartDate, todayInFinland } from '../../utils/passDates';

const PLAN_NAMES = { day: 'Day Pass', '3day': '3-Day Pass', week: 'Week Pass', month: 'Month Pass', comped: 'Pass', company: 'Pass' };

/**
 * A pass bought in advance hasn't started, so the account still reads as free — without this the
 * buyer would think the purchase failed. Shows each upcoming pass with its start, and lets the buyer
 * move a bought one (the backend refuses admin grants and passes that have started).
 */
function UpcomingPass({ pass }) {
  const { refreshAccount } = useAuth();
  const [editing, setEditing] = useState(false);
  const [date, setDate] = useState(() => finnishDateOf(pass.starts_at));
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(null);
  const today = todayInFinland();

  const save = async () => {
    setSaving(true);
    setError(null);
    try {
      await postChangePassStartDate(pass.id, date);
      await refreshAccount();
      setEditing(false);
    } catch (err) {
      setError(err.message || 'Could not change the date.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="flex flex-wrap items-center justify-center gap-x-3 gap-y-1.5">
      <span className="flex items-center gap-1.5">
        <CalendarDays className="w-3.5 h-3.5 text-purple-300 flex-shrink-0" />
        Your {PLAN_NAMES[pass.plan] || 'pass'} starts{' '}
        <span className="font-semibold">{formatPassTime(pass.starts_at)}</span> (Finnish time)
      </span>
      {pass.can_change_date && !editing && (
        <button type="button" onClick={() => setEditing(true)} className="text-purple-300 underline hover:text-purple-200">
          Change date
        </button>
      )}
      {editing && (
        <span className="flex items-center gap-2">
          <input
            type="date"
            aria-label="New start date"
            value={date}
            min={today}
            max={latestStartDate(today)}
            onChange={(e) => setDate(e.target.value)}
            className="rounded bg-slate-800 border border-slate-600 px-2 py-0.5 text-white [color-scheme:dark]"
          />
          <button
            type="button"
            onClick={save}
            disabled={saving || !date}
            className="flex items-center gap-1 rounded bg-purple-600 hover:bg-purple-500 px-2 py-0.5 font-semibold text-white disabled:opacity-60"
          >
            {saving && <Loader2 className="w-3 h-3 animate-spin" />}
            Save
          </button>
          <button type="button" onClick={() => setEditing(false)} className="text-gray-400 hover:text-gray-300">
            Cancel
          </button>
        </span>
      )}
      {error && <span className="w-full text-center text-red-300">{error}</span>}
    </div>
  );
}

function UpcomingPassNotice() {
  const { upcomingPasses } = useAuth();
  if (!upcomingPasses?.length) return null;
  return (
    <div role="status" className="bg-purple-500/10 border-b border-purple-500/30 text-purple-100 text-xs px-3 py-1.5 space-y-1">
      {upcomingPasses.map((pass) => (
        <UpcomingPass key={pass.id} pass={pass} />
      ))}
    </div>
  );
}

export default UpcomingPassNotice;
