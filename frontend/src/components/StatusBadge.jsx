import React, { memo } from "react";

const STATUS_MAP = {
  Resolved: "bg-emerald-50 text-emerald-700 border-emerald-200",
  "In Progress": "bg-sky-50 text-sky-700 border-sky-200",
  Pending: "bg-amber-50 text-amber-700 border-amber-200",
  Escalated: "bg-rose-50 text-rose-700 border-rose-200",
  Completed: "bg-emerald-50 text-emerald-700 border-emerald-200",
  Approved: "bg-indigo-50 text-indigo-700 border-indigo-200",
  Recommended: "bg-violet-50 text-violet-700 border-violet-200",
  Deferred: "bg-slate-100 text-slate-600 border-slate-200",
  Critical: "bg-rose-600 text-white border-rose-700",
  High: "bg-orange-50 text-orange-700 border-orange-200",
  Medium: "bg-sky-50 text-sky-700 border-sky-200",
  Low: "bg-slate-100 text-slate-600 border-slate-200",
  "Verified by Officer": "bg-emerald-50 text-emerald-700 border-emerald-200",
  "Needs Field Inspection": "bg-amber-50 text-amber-700 border-amber-200",
  "AI Hypothesis - Requires Officer Verification": "bg-indigo-50 text-indigo-700 border-indigo-200",
};

function StatusBadge({ value }) {
  const cls = STATUS_MAP[value] || "bg-slate-100 text-slate-700 border-slate-200";
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border whitespace-nowrap ${cls}`}>
      {value}
    </span>
  );
}

export default memo(StatusBadge);
