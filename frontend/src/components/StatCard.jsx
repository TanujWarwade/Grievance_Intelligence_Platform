import React, { memo } from "react";

function StatCard({ title, value, subtitle, icon: Icon, accent = "navy", badge }) {
  const accentStyles = {
    navy: "bg-navy-900 text-white",
    emerald: "bg-emerald-50 text-emerald-700 border border-emerald-200",
    amber: "bg-amber-50 text-amber-700 border border-amber-200",
    rose: "bg-rose-50 text-rose-700 border border-rose-200",
    indigo: "bg-indigo-50 text-indigo-700 border border-indigo-200",
  };

  return (
    <div className="bg-white rounded-xl border border-slate-200/90 shadow-card p-5 flex flex-col justify-between transition-all hover:shadow-elevated hover:border-slate-300">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">{title}</p>
          <p className="mt-2 text-3xl font-bold text-navy-900 tabular-nums tracking-tight">{value}</p>
        </div>
        {Icon && (
          <div className={`w-10 h-10 rounded-lg flex items-center justify-center shrink-0 ${accentStyles[accent] || accentStyles.navy}`}>
            <Icon className="w-5 h-5" />
          </div>
        )}
      </div>
      <div className="mt-3 pt-3 border-t border-slate-100 flex items-center justify-between gap-2 text-xs">
        <span className="text-slate-600">{subtitle}</span>
        {badge && (
          <span className="px-2 py-0.5 rounded-full font-medium bg-slate-100 text-slate-700 shrink-0">
            {badge}
          </span>
        )}
      </div>
    </div>
  );
}

export default memo(StatCard);
