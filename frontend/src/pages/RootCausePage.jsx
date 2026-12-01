import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowUpRight,
  GitBranchPlus,
  Layers,
  MapPin,
  RefreshCw,
  ShieldAlert,
} from "lucide-react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";
import AiDisclaimerBanner from "../components/AiDisclaimerBanner";
import StatusBadge from "../components/StatusBadge";

export default function RootCausePage() {
  const { permissions } = useAuth();
  const [clusters, setClusters] = useState([]);
  const [meta, setMeta] = useState({ districts: [], departments: [] });
  const [department, setDepartment] = useState("");
  const [district, setDistrict] = useState("");
  const [loading, setLoading] = useState(true);
  const [recomputing, setRecomputing] = useState(false);

  const loadClusters = async (deptVal = department, distVal = district) => {
    setLoading(true);
    try {
      const [rcRes, metaRes] = await Promise.all([
        api.getRootCauses({ department: deptVal, district: distVal }),
        meta.districts.length ? Promise.resolve(meta) : api.getComplaintsMeta(),
      ]);
      setClusters(rcRes);
      if (!meta.districts.length) setMeta(metaRes);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadClusters();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleRecompute = async () => {
    setRecomputing(true);
    try {
      await api.recomputeClusters();
      await loadClusters();
    } catch (err) {
      alert(err.message);
    } finally {
      setRecomputing(false);
    }
  };

  const handleVerificationChange = async (clusterId, newStatus) => {
    try {
      const updated = await api.verifyCluster(clusterId, newStatus);
      setClusters((prev) => prev.map((c) => (c.id === clusterId ? updated : c)));
    } catch (err) {
      alert(err.message);
    }
  };

  return (
    <div className="space-y-6">
      <AiDisclaimerBanner
        variant="amber"
        title="Explainable AI Root-Cause Hypotheses — Not Verified Facts"
        message="Clusters are discovered automatically via Agglomerative Clustering over bilingual grievance vectors. Every root-cause summary represents a statistical hypothesis with supporting complaint patterns and confidence scores; field officer inspection is required before confirmation."
      />

      {/* Filter & Recompute Bar */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-card p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <div className="w-9 h-9 rounded-lg bg-navy-900 text-white flex items-center justify-center">
            <GitBranchPlus className="w-5 h-5" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-navy-900">
              Discovered Service-Delivery Clusters ({clusters.length})
            </h3>
            <p className="text-xs text-slate-500">
              Recurring problem clusters ranked by repeat complaint volume
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <select
            aria-label="Filter root causes by department"
            value={department}
            onChange={(e) => {
              setDepartment(e.target.value);
              loadClusters(e.target.value, district);
            }}
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium"
          >
            <option value="">All Departments</option>
            {meta.departments.map((d) => (
              <option key={d} value={d}>{d}</option>
            ))}
          </select>

          <select
            aria-label="Filter root causes by district"
            value={district}
            onChange={(e) => {
              setDistrict(e.target.value);
              loadClusters(department, e.target.value);
            }}
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium"
          >
            <option value="">All Districts</option>
            {meta.districts.map((d) => (
              <option key={d} value={d}>{d}</option>
            ))}
          </select>

          {permissions.can_run_ai && (
            <button
              onClick={handleRecompute}
              disabled={recomputing}
              className="inline-flex items-center gap-1.5 rounded-lg bg-navy-900 hover:bg-navy-800 text-white px-3.5 py-1.5 text-xs font-semibold disabled:opacity-60"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${recomputing ? "animate-spin" : ""}`} />
              {recomputing ? "Clustering..." : "Recompute AI Clusters"}
            </button>
          )}
        </div>
      </div>

      {/* Clusters Grid */}
      {loading ? (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          {[...Array(4)].map((_, i) => (
            <div key={i} className="h-64 bg-white rounded-xl border border-slate-200 animate-pulse" />
          ))}
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          {clusters.map((cluster) => (
            <div
              key={cluster.id}
              className="bg-white rounded-xl border border-slate-200 shadow-card p-5 flex flex-col justify-between space-y-4 hover:border-navy-600/50 transition-all"
            >
              <div className="space-y-3">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs font-bold px-2 py-0.5 rounded bg-navy-900 text-white">
                      {cluster.cluster_code}
                    </span>
                    <span className="text-[11px] font-semibold px-2 py-0.5 rounded-full bg-indigo-50 text-indigo-700 border border-indigo-200">
                      AI Confidence: {Math.round(cluster.confidence_score * 100)}%
                    </span>
                  </div>
                  <StatusBadge value={cluster.verification_status} />
                </div>

                <div>
                  <h4 className="text-base font-bold text-navy-900 leading-snug">{cluster.title}</h4>
                  <p className="text-xs text-slate-500 mt-1">
                    {cluster.department} • Category: <b className="text-slate-700">{cluster.category}</b>
                  </p>
                </div>

                {/* Metrics Strip */}
                <div className="grid grid-cols-3 gap-2 rounded-lg bg-slate-50 border border-slate-200 p-3 text-center">
                  <div>
                    <p className="text-[10px] uppercase font-semibold text-slate-500">Cluster Volume</p>
                    <p className="text-lg font-bold text-navy-900 tabular-nums">{cluster.complaint_count}</p>
                  </div>
                  <div className="border-x border-slate-200">
                    <p className="text-[10px] uppercase font-semibold text-slate-500">Repeat Cases</p>
                    <p className="text-lg font-bold text-rose-600 tabular-nums">{cluster.repeat_count}</p>
                  </div>
                  <div>
                    <p className="text-[10px] uppercase font-semibold text-slate-500">Primary District</p>
                    <p className="text-sm font-bold text-navy-900 mt-1 truncate">{cluster.primary_district}</p>
                  </div>
                </div>

                {/* Hypothesis Callout */}
                <div className="rounded-lg bg-indigo-50/60 border border-indigo-200/80 p-3.5">
                  <p className="text-[11px] font-bold uppercase tracking-wider text-indigo-800 flex items-center gap-1.5 mb-1">
                    <ShieldAlert className="w-3.5 h-3.5" /> Model-Generated Root-Cause Hypothesis
                  </p>
                  <p className="text-xs text-slate-800 leading-relaxed">{cluster.hypothesis_summary}</p>
                </div>

                {/* Supporting Patterns */}
                <div>
                  <p className="text-xs font-semibold text-slate-600 mb-1.5 flex items-center gap-1">
                    <Layers className="w-3.5 h-3.5" /> Supporting Complaint Patterns
                  </p>
                  <ul className="space-y-1 text-xs text-slate-600">
                    {(cluster.supporting_patterns || []).map((pt, i) => (
                      <li key={i} className="flex items-start gap-2">
                        <span className="w-1.5 h-1.5 rounded-full bg-amber-500 mt-1.5 shrink-0" />
                        <span>{pt}</span>
                      </li>
                    ))}
                  </ul>
                </div>

                {/* Affected Districts & Samples */}
                <div className="flex flex-wrap items-center gap-1.5 pt-1">
                  <span className="text-[11px] font-semibold text-slate-500 flex items-center gap-1 mr-1">
                    <MapPin className="w-3 h-3" /> Districts:
                  </span>
                  {cluster.affected_districts.map((d) => (
                    <span
                      key={d}
                      className="text-[11px] px-2 py-0.5 rounded bg-slate-100 text-slate-700 font-medium"
                    >
                      {d}
                    </span>
                  ))}
                </div>

                <div className="rounded-lg border border-emerald-200 bg-emerald-50/60 p-3 text-xs">
                  <span className="font-bold text-emerald-900">Suggested Preventive Action: </span>
                  <span className="text-emerald-950">{cluster.suggested_intervention}</span>
                </div>
              </div>

              {/* Footer Controls */}
              <div className="pt-3 border-t border-slate-100 flex flex-wrap items-center justify-between gap-2">
                {permissions.can_run_ai ? (
                  <select
                    aria-label={`Verification status for ${cluster.cluster_code}`}
                    value={cluster.verification_status}
                    onChange={(e) => handleVerificationChange(cluster.id, e.target.value)}
                    className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs font-semibold text-slate-700"
                  >
                    <option value="AI Hypothesis - Requires Officer Verification">
                      AI Hypothesis - Requires Officer Verification
                    </option>
                    <option value="Needs Field Inspection">Needs Field Inspection</option>
                    <option value="Verified by Officer">Verified by Officer</option>
                  </select>
                ) : (
                  <span className="text-[11px] text-slate-600">Read-only verification view</span>
                )}

                <Link
                  to="/recommendations"
                  className="inline-flex items-center gap-1 text-xs font-semibold text-navy-800 hover:text-navy-950"
                >
                  Open Recommendations <ArrowUpRight className="w-3.5 h-3.5" />
                </Link>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
