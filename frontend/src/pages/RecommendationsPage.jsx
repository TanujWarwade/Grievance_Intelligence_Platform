import React, { useEffect, useState } from "react";
import { Check, Lightbulb, Sparkles, UserCheck } from "lucide-react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";
import AiDisclaimerBanner from "../components/AiDisclaimerBanner";
import StatusBadge from "../components/StatusBadge";

export default function RecommendationsPage() {
  const { permissions } = useAuth();
  const [items, setItems] = useState([]);
  const [filterStatus, setFilterStatus] = useState("");
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);

  const load = async (st = filterStatus) => {
    setLoading(true);
    try {
      const res = await api.getInterventions({ status: st });
      setItems(res);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleApprove = async (id, nextStatus) => {
    try {
      const updated = await api.updateIntervention(id, { status: nextStatus });
      setItems((prev) => prev.map((it) => (it.id === id ? updated : it)));
    } catch (err) {
      alert(err.message);
    }
  };

  const handleGenerate = async () => {
    setGenerating(true);
    try {
      const res = await api.generateRecommendations();
      alert(res.message);
      await load();
    } catch (err) {
      alert(err.message);
    } finally {
      setGenerating(false);
    }
  };

  return (
    <div className="space-y-6">
      <AiDisclaimerBanner
        title="AI Recommendation Engine for Government Officers"
        message="Structured preventive interventions paired with problem statements and possible root causes. Officers retain full authority to approve, inspect, or defer recommendations."
      />

      <div className="bg-white rounded-xl border border-slate-200 shadow-card p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <div className="w-9 h-9 rounded-lg bg-navy-900 text-white flex items-center justify-center">
            <Lightbulb className="w-5 h-5 text-amber-400" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-navy-900">
              Actionable Departmental Recommendations ({items.length})
            </h3>
            <p className="text-xs text-slate-500">
              Approve recommendations to move them into field execution and impact tracking
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            aria-label="Filter recommendations by status"
            value={filterStatus}
            onChange={(e) => {
              setFilterStatus(e.target.value);
              load(e.target.value);
            }}
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium"
          >
            <option value="">All Statuses</option>
            <option value="Recommended">Recommended</option>
            <option value="Approved">Approved</option>
            <option value="In Progress">In Progress</option>
            <option value="Completed">Completed</option>
            <option value="Deferred">Deferred</option>
          </select>

          {permissions.can_run_ai && (
            <button
              onClick={handleGenerate}
              disabled={generating}
              className="inline-flex items-center gap-1.5 rounded-lg bg-navy-900 hover:bg-navy-800 text-white px-3.5 py-1.5 text-xs font-semibold"
            >
              <Sparkles className="w-3.5 h-3.5 text-amber-400" />
              {generating ? "Generating..." : "Sync From Clusters"}
            </button>
          )}
        </div>
      </div>

      {loading ? (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          {[...Array(4)].map((_, i) => (
            <div key={i} className="h-56 bg-white rounded-xl border border-slate-200 animate-pulse" />
          ))}
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          {items.map((rec) => (
            <div
              key={rec.id}
              className="bg-white rounded-xl border border-slate-200 shadow-card p-5 flex flex-col justify-between space-y-4"
            >
              <div className="space-y-3">
                <div className="flex items-center justify-between gap-2 flex-wrap">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs font-bold px-2 py-0.5 rounded bg-navy-900 text-white">
                      {rec.intervention_code}
                    </span>
                    <StatusBadge value={rec.priority} />
                    <span className="text-[11px] font-semibold text-indigo-700 bg-indigo-50 px-2 py-0.5 rounded border border-indigo-200">
                      AI Confidence {Math.round(rec.ai_confidence * 100)}%
                    </span>
                  </div>
                  <StatusBadge value={rec.status} />
                </div>

                <div>
                  <h4 className="text-base font-bold text-navy-900">{rec.title}</h4>
                  <p className="text-xs text-slate-500 mt-0.5">
                    {rec.district} • {rec.department} • Assigned: <b>{rec.assigned_officer_role}</b>
                  </p>
                </div>

                <div className="space-y-2 text-xs">
                  <div className="rounded-lg bg-slate-50 border border-slate-200 p-3">
                    <span className="font-bold text-navy-900">Problem: </span>
                    <span className="text-slate-700">{rec.problem_statement}</span>
                  </div>
                  <div className="rounded-lg bg-indigo-50/50 border border-indigo-200 p-3">
                    <span className="font-bold text-indigo-900">Possible Root Cause (AI Hypothesis): </span>
                    <span className="text-slate-700">{rec.possible_root_cause}</span>
                  </div>
                  <div className="rounded-lg bg-emerald-50/70 border border-emerald-200 p-3">
                    <span className="font-bold text-emerald-900">Suggested Intervention: </span>
                    <span className="text-emerald-950">{rec.recommended_action}</span>
                  </div>
                </div>
              </div>

              <div className="pt-3 border-t border-slate-100 flex flex-wrap items-center justify-between gap-2">
                <span className="text-xs text-slate-500 flex items-center gap-1">
                  <UserCheck className="w-3.5 h-3.5" />
                  Baseline: <b>{rec.baseline_monthly_complaints}</b> related cases
                </span>

                {permissions.can_approve_interventions ? (
                  <div className="flex items-center gap-2">
                    {rec.status === "Recommended" && (
                      <>
                        <button
                          onClick={() => handleApprove(rec.id, "Approved")}
                          className="inline-flex items-center gap-1 rounded-lg bg-navy-900 hover:bg-navy-800 text-white px-3 py-1.5 text-xs font-semibold"
                        >
                          <Check className="w-3.5 h-3.5" /> Approve Action
                        </button>
                        <button
                          onClick={() => handleApprove(rec.id, "Deferred")}
                          className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-50"
                        >
                          Defer
                        </button>
                      </>
                    )}
                    {rec.status === "Approved" && (
                      <button
                        onClick={() => handleApprove(rec.id, "In Progress")}
                        className="rounded-lg bg-sky-700 hover:bg-sky-800 text-white px-3 py-1.5 text-xs font-semibold"
                      >
                        Start Execution
                      </button>
                    )}
                    {rec.status === "In Progress" && (
                      <button
                        onClick={() => handleApprove(rec.id, "Completed")}
                        className="rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white px-3 py-1.5 text-xs font-semibold"
                      >
                        Mark Completed
                      </button>
                    )}
                  </div>
                ) : (
                  <span className="text-[11px] text-slate-600">Approval restricted to Collector / Nodal Officer</span>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
