import React from 'react';

/** Generic icon + value + label tile used across the weather/cloud pages. */
function StatTile({ icon: Icon, iconColor = 'text-gray-300', value, label, sub, valueColor = 'text-white' }) {
  return (
    <div className="bg-slate-700/50 rounded-xl p-4 text-center">
      {Icon && <Icon className={`w-6 h-6 mx-auto mb-2 ${iconColor}`} />}
      <div className={`text-2xl md:text-3xl font-bold ${valueColor}`}>{value}</div>
      <div className="text-xs md:text-sm text-gray-300 mt-1">{label}</div>
      {sub && <div className="text-[11px] text-gray-400 mt-1">{sub}</div>}
    </div>
  );
}

export default StatTile;
