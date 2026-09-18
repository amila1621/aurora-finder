import React from 'react';
import { Sparkles, Brain, TrendingUp, TrendingDown } from 'lucide-react';
import { scoreStatus } from './format';

/**
 * Renders `snapshot.aurora` — the richer score shape (base_score +
 * ai_adjustment + confidence + key_factors), not just a single number.
 */
function AuroraScoreWidget({ aurora, compact = false }) {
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

      <div className="flex items-center gap-5">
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
          <div className="flex-1 space-y-1.5 text-xs">
            <div className="flex justify-between">
              <span className="text-gray-300">Base score</span>
              <span className="font-semibold text-white">{baseScore ?? '--'}</span>
            </div>
            <div className="flex justify-between items-center">
              <span className="text-gray-300 flex items-center gap-1">
                <Brain className="w-3 h-3" /> AI adjustment
              </span>
              <span className={`font-semibold flex items-center gap-0.5 ${aiAdjustment > 0 ? 'text-green-400' : aiAdjustment < 0 ? 'text-red-400' : 'text-gray-300'}`}>
                {aiAdjustment > 0 ? <TrendingUp className="w-3 h-3" /> : aiAdjustment < 0 ? <TrendingDown className="w-3 h-3" /> : null}
                {aiAdjustment > 0 ? '+' : ''}{aiAdjustment ?? 0}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-300">Confidence</span>
              <span className="font-semibold text-white">{confidence ?? '--'}%</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-300">AI model</span>
              <span className={`font-semibold ${aiAvailable ? 'text-green-400' : 'text-gray-400'}`}>
                {aiAvailable ? 'Active' : 'Unavailable'}
              </span>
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
    </div>
  );
}

export default AuroraScoreWidget;
