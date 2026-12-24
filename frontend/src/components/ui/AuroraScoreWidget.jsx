import React from 'react';
import { Link } from 'react-router-dom';
import { Sparkles, Brain, TrendingUp, TrendingDown, Lock } from 'lucide-react';
import { scoreStatus } from './format';

/**
 * Renders `snapshot.aurora` — the richer score shape (base_score +
 * ai_adjustment + confidence + key_factors), not just a single number.
 *
 * `tier`: premium accounts get the AI adjustment around the clock; free accounts only get it
 * during the optimal viewing window (see `dashboard/service.py::build_free_snapshot_dict`) —
 * `aiAvailable` is real either way, never faked. When a free account's AI is currently down
 * for that reason (not a genuine outage), the "AI model" row becomes a premium upsell instead
 * of a plain "Unavailable", since upgrading would actually fix it right now.
 */
function AuroraScoreWidget({ aurora, tier = 'free', compact = false }) {
  if (!aurora) {
    return (
      <div className="bg-slate-900/75 backdrop-blur-md rounded-xl p-6 border border-purple-500/45 animate-pulse h-full">
        <div className="h-5 w-40 bg-white/5 rounded mb-4" />
        <div className="h-24 bg-white/5 rounded-lg" />
      </div>
    );
  }

  const { score, base_score: baseScore, ai_adjustment: aiAdjustment, ai_available: aiAvailable, ai_rationale: aiRationale, confidence, key_factors: keyFactors = [] } = aurora;
  const status = scoreStatus(score);
  const showAiUpsell = tier !== 'premium' && !aiAvailable;

  // Ring geometry
  const R = 54;
  const CIRC = 2 * Math.PI * R;
  const pct = Math.max(0, Math.min(100, score ?? 0)) / 100;
  const dashOffset = CIRC * (1 - pct);

  return (
    <div className="bg-slate-900/75 backdrop-blur-md rounded-xl p-4 md:p-6 border border-purple-500/45 h-full flex flex-col">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <Sparkles className="w-5 h-5 text-purple-400" />
          <h3 className="text-sm md:text-base font-bold text-white">Aurora Score</h3>
        </div>
        <span className={`text-xs font-bold px-2 py-1 rounded-full bg-slate-800/60 ${status.color}`}>
          {status.label}
        </span>
      </div>

      <div className="flex flex-wrap items-center justify-center gap-x-3 gap-y-4 2xl:gap-x-5">
        <div className="relative w-28 h-28 flex-shrink-0">
          <svg viewBox="0 0 128 128" className="w-28 h-28 -rotate-90">
            <circle cx="64" cy="64" r={R} fill="none" stroke="currentColor" className="text-slate-700/60" strokeWidth="10" />
            <circle
              cx="64" cy="64" r={R} fill="none"
              className={status.ring}
              stroke="currentColor"
              strokeWidth="10"
              strokeLinecap="round"
              strokeDasharray={CIRC}
              strokeDashoffset={dashOffset}
              style={{ transition: 'stroke-dashoffset 0.6s ease-out' }}
            />
          </svg>
          <div className="absolute inset-0 flex flex-col items-center justify-center">
            <span className={`text-3xl font-bold ${status.color}`}>{score ?? '--'}</span>
            <span className="text-[10px] text-gray-400">/ 100</span>
          </div>
        </div>

        {!compact && (
          <div className="flex-1 min-w-[7.5rem] space-y-1.5 text-xs">
            <div className="flex justify-between gap-2">
              <span className="text-gray-300">Base score</span>
              <span className="font-semibold text-white">{baseScore ?? '--'}</span>
            </div>
            <div className="flex justify-between items-center gap-2">
              <span className="text-gray-300 flex items-center gap-1">
                <Brain className="w-3 h-3" /> AI adjustment
              </span>
              <span className={`font-semibold flex items-center gap-0.5 ${aiAdjustment > 0 ? 'text-green-400' : aiAdjustment < 0 ? 'text-red-400' : 'text-gray-300'}`}>
                {aiAdjustment > 0 ? <TrendingUp className="w-3 h-3" /> : aiAdjustment < 0 ? <TrendingDown className="w-3 h-3" /> : null}
                {aiAdjustment > 0 ? '+' : ''}{aiAdjustment ?? 0}
              </span>
            </div>
            <div className="flex justify-between gap-2">
              <span className="text-gray-300">Confidence</span>
              <span className="font-semibold text-white">{confidence ?? '--'}%</span>
            </div>
            <div className="flex justify-between items-center gap-2">
              <span className="text-gray-300 whitespace-nowrap">AI model</span>
              {showAiUpsell ? (
                <Link
                  to="/pricing"
                  className="inline-flex items-center gap-1 text-purple-300 hover:text-purple-200 transition-colors"
                >
                  <Lock className="w-3 h-3 flex-shrink-0" />
                  <span className="text-[10px] font-semibold">24/7 with Premium</span>
                </Link>
              ) : (
                <span className={`font-semibold ${aiAvailable ? 'text-green-400' : 'text-gray-400'}`}>
                  {aiAvailable ? 'Active' : 'Unavailable'}
                </span>
              )}
            </div>
          </div>
        )}
      </div>

      {!compact && aiRationale && (
        <p className="text-xs text-gray-300 mt-4 pt-3 border-t border-slate-700/50 leading-relaxed italic">
          "{aiRationale}"
        </p>
      )}

      {!compact && keyFactors.length > 0 && (
        <div className="mt-4 flex flex-wrap gap-1.5">
          {keyFactors.map((factor) => (
            <span
              key={factor.name}
              className={`text-[11px] px-2 py-1 rounded-full border ${
                factor.impact === 'positive'
                  ? 'bg-green-500/20 border-green-500/45 text-green-300'
                  : 'bg-red-500/20 border-red-500/45 text-red-300'
              }`}
            >
              {factor.name}: {factor.value}
            </span>
          ))}
        </div>
      )}

      {/* `flex-1` soaks up whatever vertical space is left in this card — free-tier content
          (no rationale outside the viewing window, fewer factors) is shorter than premium's,
          so this banner grows to fill the gap instead of leaving dead space at the bottom. */}
      {!compact && tier !== 'premium' && (
        <div className="flex-1 mt-4 pt-4 border-t border-slate-700/50 flex flex-col items-center justify-center gap-1.5 text-center min-h-[6rem]">
          <Lock className="w-5 h-5 text-purple-300" />
          <span className="text-xs font-semibold text-white">Unlock full AI analysis</span>
          <span className="text-[11px] text-gray-300 leading-snug max-w-[220px]">
            Premium gets round-the-clock AI insight on every score, not just during the viewing window.
          </span>
          <Link
            to="/pricing"
            className="mt-1 text-[11px] font-semibold text-white bg-purple-600 hover:bg-purple-500 rounded-lg px-3 py-1.5 transition-colors"
          >
            Get a pass
          </Link>
        </div>
      )}
    </div>
  );
}

export default AuroraScoreWidget;
