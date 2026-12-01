import React, { useEffect, useState } from "react";
import { CheckCircle2, Plus, TrendingDown, X } from "lucide-react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";
import StatusBadge from "../components/StatusBadge";

export default function InterventionsPage() {
  const { permissions } = useAuth();
  const [interventions, setInterventions] = useState([]);
  const [selected, setSelected] = useState(null);
  const [meta, setMeta] = useState({ districts: [], departments: [] });
  const [postCount, setPostCount] = useState("");
  const [impactNotes, setImpactNotes] = useState("");
  const [nextStatus, setNextStatus] = useState("In Progress");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const [showNew, setShowNew] = useState(false);
  const [newForm, setNewForm] = useState({
    title: "",
    problem_statement: "",
    possible_root_cause: "",
    recommended_action: "",
    district: "Bhopal",
    department: "Public Health Engineering (Drinking Water)",
    priority: "High",
  });

  const loadData = async () => {
    try {
      const [ivRes, metaRes] = await Promise.all([api.getInterventions(), api.getComplaintsMeta()]);
      setInterventions(ivRes);
      setMeta(metaRes);
      if (ivRes.length && !selected) {
        selectItem(ivRes[0]);
      }
    } catch (err) {
      console.error(err);
    }
  };

  const selectItem = (item) => {
    setSelected(item);
    setPostCount(item.post_intervention_complaints ?? "");
    setImpactNotes(item.impact_notes || "");
    setNextStatus(item.status);
  };

  useEffect(() => {
    loadData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (!showNew) return;
    const onKeyDown = (e) => {
      if (e.key === "Escape") setShowNew(false);
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [showNew]);

  const handleUpdate = async (e) => {
    e.preventDefault();
    if (!selected) return;
    setSaving(true);
    try {
      const payload = {
        status: nextStatus,
        impact_notes: impactNotes,
        ...(postCount !== "" ? { post_intervention_complaints: Number(postCount) } : {}),
      };
      const updated = await api.updateIntervention(selected.id, payload);
      setInterventions((prev) => prev.map((it) => (it.id === updated.id ? updated : it)));
      selectItem(updated);
      setError("");
    } catch (err) {
      setError(err.message || "Failed to update intervention");
    } finally {
      setSaving(false);
    }
  };

  const handleCreateCustom = async (e) => {
    e.preventDefault();
    setError("");
    try {
      const created = await api.createIntervention(newForm);
      setInterventions((prev) => [...prev, created]);
      selectItem(created);
      setShowNew(false);
    } catch (err) {
      setError(err.message || "Failed to create intervention");
    }
  };

  const calcReduction = (item) => {
    if (item.post_intervention_complaints == null || item.baseline_monthly_complaints <= 0) return null;
    return Math.round(
      ((item.baseline_monthly_complaints - item.post_intervention_complaints) /
        item.baseline_monthly_complaints) *
        100
    );
  };

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-xl border border-slate-200 shadow-card p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <div className="w-9 h-9 rounded-lg bg-navy-900 text-white flex items-center justify-center">
            <CheckCircle2 className="w-5 h-5 text-emerald-400" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-navy-900">
              Intervention Execution & Post-Action Trend Tracker
            </h3>
            <p className="text-xs text-slate-500">
              Track departmental actions and monitor subsequent complaint volume reductions
            </p>
          </div>
        </div>

        {permissions.can_edit_complaints && (
          <button
            onClick={() => setShowNew(true)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-amber-500 hover:bg-amber-600 text-navy-950 font-bold px-3.5 py-2 text-xs"
          >
            <Plus className="w-4 h-4" /> Log Custom Intervention
          </button>
        )}
      </div>

      {error && (
        <div role="alert" className="rounded-xl bg-rose-50 border border-rose-200 p-3.5 text-xs font-medium text-rose-700">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        {/* Left List */}
        <div className="xl:col-span-5 bg-white rounded-xl border border-slate-200 shadow-card overflow-hidden">
          <div className="px-4 py-3 border-b border-slate-200 bg-slate-50 text-xs font-bold uppercase tracking-wider text-slate-600">
            Active & Proposed Interventions ({interventions.length})
          </div>
          <div className="divide-y divide-slate-100 max-h-[600px] overflow-y-auto">
            {interventions.map((item) => {
              const reduction = calcReduction(item);
              const isSel = selected?.id === item.id;
              return (
                <button
                  key={item.id}
                  onClick={() => selectItem(item)}
                  className={`w-full text-left p-4 transition-colors hover:bg-slate-50 ${
                    isSel ? "bg-indigo-50/70 border-l-4 border-navy-900" : ""
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono text-xs font-bold text-navy-900">
                      {item.intervention_code}
                    </span>
                    <StatusBadge value={item.status} />
                  </div>
                  <p className="text-sm font-bold text-slate-900 mt-1 line-clamp-1">{item.title}</p>
                  <p className="text-xs text-slate-600 mt-0.5 truncate">
                    {item.district} • {item.department}
                  </p>
                  <div className="mt-2 flex items-center justify-between text-[11px]">
                    <span className="text-slate-600">
                      Baseline: <b>{item.baseline_monthly_complaints}</b> cases
                    </span>
                    {reduction !== null && (
                      <span className="inline-flex items-center gap-1 font-bold text-emerald-700">
                        <TrendingDown className="w-3.5 h-3.5" /> {reduction}% reduction
                      </span>
                    )}
                  </div>
                </button>
              );
            })}
          </div>
        </div>

        {/* Right Detail & Trend Chart */}
        <div className="xl:col-span-7 bg-white rounded-xl border border-slate-200 shadow-card p-6 space-y-5">
          {selected ? (
            <>
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <span className="font-mono text-xs font-bold text-navy-700">
                    {selected.intervention_code} • {selected.assigned_officer_role}
                  </span>
                  <h4 className="text-lg font-extrabold text-navy-900 mt-0.5">{selected.title}</h4>
                  <p className="text-xs text-slate-500">
                    {selected.district} • {selected.department}
                    {selected.approved_by ? ` • Approved by ${selected.approved_by}` : ""}
                  </p>
                </div>
                <StatusBadge value={selected.status} />
              </div>

              <div className="grid sm:grid-cols-2 gap-3 text-xs">
                <div className="rounded-lg bg-slate-50 border border-slate-200 p-3">
                  <p className="font-bold text-navy-900 mb-1">Recommended Preventive Action</p>
                  <p className="text-slate-700 leading-relaxed">{selected.recommended_action}</p>
                </div>
                <div className="rounded-lg bg-indigo-50/50 border border-indigo-200 p-3">
                  <p className="font-bold text-indigo-900 mb-1">Before / After Summary</p>
                  <p className="text-slate-700">
                    Baseline Cluster Count: <b>{selected.baseline_monthly_complaints}</b>
                  </p>
                  <p className="text-slate-700 mt-1">
                    Post-Intervention Count:{" "}
                    <b>
                      {selected.post_intervention_complaints !== null
                        ? selected.post_intervention_complaints
                        : "Pending measurement"}
                    </b>
                  </p>
                </div>
              </div>

              {/* Trend Chart */}
              <div>
                <p className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2">
                  Complaint Trend Trajectory (Pre vs. Post Intervention)
                </p>
                <div className="h-52 border border-slate-100 rounded-xl p-2">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={selected.trend_series || []}>
                      <defs>
                        <linearGradient id="ivTrend" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#059669" stopOpacity={0.28} />
                          <stop offset="95%" stopColor="#059669" stopOpacity={0.02} />
                        </linearGradient>
                      </defs>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="period" tick={{ fontSize: 10 }} />
                      <YAxis tick={{ fontSize: 11 }} />
                      <Tooltip contentStyle={{ fontSize: "12px", borderRadius: "8px" }} />
                      <Area
                        type="monotone"
                        dataKey="complaints"
                        name="Complaints"
                        stroke="#059669"
                        strokeWidth={2.5}
                        fill="url(#ivTrend)"
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              </div>

              {/* Officer Progress Update Form */}
              <form onSubmit={handleUpdate} className="pt-4 border-t border-slate-200 space-y-3">
                <p className="text-xs font-bold text-navy-900">Update Execution Status & Observed Trend</p>
                <div className="grid sm:grid-cols-2 gap-3">
                  <div>
                    <label htmlFor="iv-status" className="block text-xs font-semibold text-slate-600 mb-1">Status</label>
                    <select
                      id="iv-status"
                      disabled={!permissions.can_approve_interventions}
                      value={nextStatus}
                      onChange={(e) => setNextStatus(e.target.value)}
                      className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs font-semibold disabled:bg-slate-100"
                    >
                      <option value="Recommended">Recommended</option>
                      <option value="Approved">Approved</option>
                      <option value="In Progress">In Progress</option>
                      <option value="Completed">Completed</option>
                      <option value="Deferred">Deferred</option>
                    </select>
                  </div>
                  <div>
                    <label htmlFor="iv-post-count" className="block text-xs font-semibold text-slate-600 mb-1">
                      Post-Intervention Complaints
                    </label>
                    <input
                      id="iv-post-count"
                      type="number"
                      min="0"
                      disabled={!permissions.can_approve_interventions}
                      value={postCount}
                      onChange={(e) => setPostCount(e.target.value)}
                      placeholder="e.g. 3"
                      className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs disabled:bg-slate-100"
                    />
                  </div>
                </div>
                <div>
                  <label htmlFor="iv-impact-notes" className="block text-xs font-semibold text-slate-600 mb-1">Field Impact Notes</label>
                  <textarea
                    id="iv-impact-notes"
                    rows={2}
                    disabled={!permissions.can_approve_interventions}
                    value={impactNotes}
                    onChange={(e) => setImpactNotes(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs disabled:bg-slate-100"
                  />
                </div>
                {permissions.can_approve_interventions && (
                  <button
                    type="submit"
                    disabled={saving}
                    className="rounded-lg bg-navy-900 hover:bg-navy-800 text-white px-4 py-2 text-xs font-semibold"
                  >
                    {saving ? "Saving..." : "Save Intervention Progress"}
                  </button>
                )}
              </form>
            </>
          ) : (
            <p className="text-sm text-slate-500 py-16 text-center">Select an intervention to inspect.</p>
          )}
        </div>
      </div>

      {/* Create Custom Modal */}
      {showNew && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label="Log Custom Departmental Intervention"
          className="fixed inset-0 z-50 bg-navy-950/60 backdrop-blur-sm flex items-center justify-center p-4"
        >
          <div className="bg-white rounded-2xl border border-slate-200 shadow-2xl w-full max-w-lg overflow-hidden">
            <div className="px-6 py-4 bg-navy-900 text-white flex items-center justify-between">
              <h3 className="font-bold text-base">Log Custom Departmental Intervention</h3>
              <button
                type="button"
                aria-label="Close modal"
                onClick={() => setShowNew(false)}
                className="p-1 rounded-lg hover:bg-white/10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleCreateCustom} className="p-6 space-y-3">
              <input
                required
                minLength={5}
                placeholder="Intervention Title"
                value={newForm.title}
                onChange={(e) => setNewForm({ ...newForm, title: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <div className="grid grid-cols-2 gap-3">
                <select
                  value={newForm.district}
                  onChange={(e) => setNewForm({ ...newForm, district: e.target.value })}
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                >
                  {meta.districts.map((d) => (
                    <option key={d} value={d}>{d}</option>
                  ))}
                </select>
                <select
                  value={newForm.department}
                  onChange={(e) => setNewForm({ ...newForm, department: e.target.value })}
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                >
                  {meta.departments.map((d) => (
                    <option key={d} value={d}>{d}</option>
                  ))}
                </select>
              </div>
              <textarea
                required
                minLength={10}
                rows={2}
                placeholder="Problem Statement"
                value={newForm.problem_statement}
                onChange={(e) => setNewForm({ ...newForm, problem_statement: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <textarea
                required
                minLength={10}
                rows={2}
                placeholder="Possible Root Cause"
                value={newForm.possible_root_cause}
                onChange={(e) => setNewForm({ ...newForm, possible_root_cause: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <textarea
                required
                minLength={10}
                rows={2}
                placeholder="Recommended Action"
                value={newForm.recommended_action}
                onChange={(e) => setNewForm({ ...newForm, recommended_action: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowNew(false)}
                  className="rounded-lg border border-slate-300 px-4 py-2 text-xs font-semibold"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="rounded-lg bg-navy-900 text-white px-4 py-2 text-xs font-semibold"
                >
                  Create Intervention
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
