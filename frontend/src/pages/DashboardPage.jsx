import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Clock,
  FileText,
  RefreshCw,
  Repeat,
  ShieldCheck,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../api/client";
import StatCard from "../components/StatCard";
import StatusBadge from "../components/StatusBadge";

export default function DashboardPage() {
  const [data, setData] = useState(null);
  const [meta, setMeta] = useState({ districts: [], departments: [] });
  const [district, setDistrict] = useState("");
  const [department, setDepartment] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadDashboard = async (distVal = district, deptVal = department) => {
    setLoading(true);
    setError("");
    try {
      const [dashRes, metaRes] = await Promise.all([
        api.getDashboard({ district: distVal, department: deptVal }),
        meta.districts.length ? Promise.resolve(meta) : api.getComplaintsMeta(),
      ]);
      setData(dashRes);
      if (!meta.districts.length) setMeta(metaRes);
    } catch (err) {
      setError(err.message || "Failed to load dashboard");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDashboard();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleFilterChange = (newDist, newDept) => {
    setDistrict(newDist);
    setDepartment(newDept);
    loadDashboard(newDist, newDept);
  };

  if (loading && !data) {
    return (
      <div className="space-y-6 animate-pulse">
        <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-5 gap-4">
          {[...Array(5)].map((_, i) => (
            <div key={i} className="h-32 bg-white rounded-xl border border-slate-200" />
          ))}
        </div>
        <div className="h-80 bg-white rounded-xl border border-slate-200" />
      </div>
    );
  }

  const kpis = data?.kpis || {};
  const openBreakdown = kpis.open_breakdown || {};

  return (
    <div className="space-y-6">
      {/* Scope Filter Bar */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-card p-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-sm font-bold text-navy-900">Statewide Operational Overview</h3>
          <p className="text-xs text-slate-500">
            Real-time metrics across Madhya Pradesh departments (synthetic demo dataset)
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <select
            value={district}
            onChange={(e) => handleFilterChange(e.target.value, department)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 focus:outline-none focus:ring-2 focus:ring-navy-700"
          >
            <option value="">All MP Districts</option>
            {meta.districts.map((d) => (
              <option key={d} value={d}>
                {d}
              </option>
            ))}
          </select>

          <select
            value={department}
            onChange={(e) => handleFilterChange(district, e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 focus:outline-none focus:ring-2 focus:ring-navy-700"
          >
            <option value="">All Departments</option>
            {meta.departments.map((d) => (
              <option key={d} value={d}>
                {d}
              </option>
            ))}
          </select>

          <button
            onClick={() => loadDashboard()}
            className="inline-flex items-center gap-1.5 rounded-lg bg-navy-900 hover:bg-navy-800 text-white px-3 py-1.5 text-xs font-semibold transition-colors"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
            Refresh
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-xl bg-rose-50 border border-rose-200 p-4 text-sm text-rose-700">
          {error}
        </div>
      )}

      {/* 5 Executive KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5 gap-4">
        <StatCard
          title="Total Complaints"
          value={kpis.total_complaints ?? 0}
          subtitle="Anonymized citizen filings"
          icon={FileText}
          accent="navy"
          badge="16 Districts"
        />
        <StatCard
          title="Resolved Complaints"
          value={kpis.resolved_complaints ?? 0}
          subtitle="Closed with departmental action"
          icon={CheckCircle2}
          accent="emerald"
        />
        <StatCard
          title="Pending Complaints"
          value={kpis.pending_complaints ?? 0}
          subtitle={`Open: ${openBreakdown.pending ?? 0} • Prog: ${openBreakdown.in_progress ?? 0} • Esc: ${openBreakdown.escalated ?? 0}`}
          icon={Clock}
          accent="amber"
        />
        <StatCard
          title="Repeat Complaints"
          value={kpis.repeat_complaints ?? 0}
          subtitle="Flagged recurring / near-duplicate"
          icon={Repeat}
          accent="rose"
          badge={`${kpis.repeat_percentage ?? 0}%`}
        />
        <StatCard
          title="Resolution Rate"
          value={`${kpis.resolution_percentage ?? 0}%`}
          subtitle="Statewide closure efficiency"
          icon={ShieldCheck}
          accent="indigo"
        />
      </div>

      {/* Charts Row 1: Monthly Trends + Department Breakdown */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        <div className="xl:col-span-7 bg-white rounded-xl border border-slate-200 shadow-card p-5">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-base font-bold text-navy-900">Monthly Complaint Trends</h3>
              <p className="text-xs text-slate-500">
                Confirmed monthly volume, resolutions, and repeat-grievance incidence
              </p>
            </div>
            <Link
              to="/predictive"
              className="text-xs font-semibold text-navy-700 hover:text-navy-900 inline-flex items-center gap-1"
            >
              View Forecasts <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data?.monthly_trends || []} margin={{ top: 10, right: 16, left: -10, bottom: 0 }}>
                <defs>
                  <linearGradient id="gradTotal" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#1b3668" stopOpacity={0.25} />
                    <stop offset="95%" stopColor="#1b3668" stopOpacity={0.02} />
                  </linearGradient>
                  <linearGradient id="gradRepeat" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#e11d48" stopOpacity={0.25} />
                    <stop offset="95%" stopColor="#e11d48" stopOpacity={0.02} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="month" tick={{ fontSize: 11, fill: "#64748b" }} />
                <YAxis tick={{ fontSize: 11, fill: "#64748b" }} />
                <Tooltip
                  contentStyle={{
                    borderRadius: "10px",
                    borderColor: "#e2e8f0",
                    fontSize: "12px",
                  }}
                />
                <Legend wrapperStyle={{ fontSize: "12px" }} />
                <Area
                  type="monotone"
                  dataKey="total"
                  name="Total Complaints"
                  stroke="#1b3668"
                  strokeWidth={2.5}
                  fill="url(#gradTotal)"
                />
                <Area
                  type="monotone"
                  dataKey="resolved"
                  name="Resolved"
                  stroke="#059669"
                  strokeWidth={2}
                  fillOpacity={0}
                />
                <Area
                  type="monotone"
                  dataKey="repeat"
                  name="Repeat Complaints"
                  stroke="#e11d48"
                  strokeWidth={2}
                  fill="url(#gradRepeat)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="xl:col-span-5 bg-white rounded-xl border border-slate-200 shadow-card p-5">
          <div className="mb-4">
            <h3 className="text-base font-bold text-navy-900">Department-Wise Statistics</h3>
            <p className="text-xs text-slate-500">
              Resolved vs. pending load and repeat burden across MP departments
            </p>
          </div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={data?.department_stats || []}
                layout="vertical"
                margin={{ top: 5, right: 16, left: 10, bottom: 5 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis type="number" tick={{ fontSize: 11, fill: "#64748b" }} />
                <YAxis
                  dataKey="short_name"
                  type="category"
                  width={105}
                  tick={{ fontSize: 11, fill: "#334155", fontWeight: 500 }}
                />
                <Tooltip contentStyle={{ borderRadius: "10px", fontSize: "12px" }} />
                <Legend wrapperStyle={{ fontSize: "12px" }} />
                <Bar dataKey="resolved" name="Resolved" stackId="a" fill="#059669" radius={[0, 0, 0, 0]} />
                <Bar dataKey="pending" name="Pending/Open" stackId="a" fill="#f59e0b" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Charts Row 2: District Statistics + High Priority Alerts */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        <div className="xl:col-span-7 bg-white rounded-xl border border-slate-200 shadow-card p-5">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-base font-bold text-navy-900">District-Wise Complaint Statistics</h3>
              <p className="text-xs text-slate-500">
                Top Madhya Pradesh districts by total grievances and repeat concentration
              </p>
            </div>
            <Link
              to="/districts"
              className="text-xs font-semibold text-navy-700 hover:text-navy-900 inline-flex items-center gap-1"
            >
              Interactive Map <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={(data?.district_stats || []).slice(0, 10)}
                margin={{ top: 10, right: 10, left: -10, bottom: 15 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis
                  dataKey="district"
                  tick={{ fontSize: 11, fill: "#334155" }}
                  angle={-20}
                  textAnchor="end"
                  height={48}
                />
                <YAxis tick={{ fontSize: 11, fill: "#64748b" }} />
                <Tooltip contentStyle={{ borderRadius: "10px", fontSize: "12px" }} />
                <Legend wrapperStyle={{ fontSize: "12px" }} />
                <Bar dataKey="total" name="Total Complaints" fill="#0b1933" radius={[4, 4, 0, 0]} />
                <Bar dataKey="repeat" name="Repeat Complaints" fill="#e11d48" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* High Priority Issue Alerts */}
        <div className="xl:col-span-5 bg-white rounded-xl border border-slate-200 shadow-card p-5 flex flex-col">
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2">
              <div className="w-7 h-7 rounded-lg bg-rose-50 text-rose-600 flex items-center justify-center">
                <AlertTriangle className="w-4 h-4" />
              </div>
              <div>
                <h3 className="text-base font-bold text-navy-900">High-Priority Issue Alerts</h3>
                <p className="text-xs text-slate-500">Unresolved Critical & Escalated grievances</p>
              </div>
            </div>
            <Link
              to="/complaints"
              className="text-xs font-semibold text-navy-700 hover:underline"
            >
              Manage All
            </Link>
          </div>

          <div className="flex-1 divide-y divide-slate-100 overflow-y-auto max-h-[290px] pr-1">
            {(data?.high_priority_alerts || []).length === 0 ? (
              <p className="text-sm text-slate-500 py-8 text-center">
                No critical open alerts for the current filter.
              </p>
            ) : (
              data.high_priority_alerts.map((alert) => (
                <div key={alert.id} className="py-3 flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="font-mono text-[11px] font-semibold text-navy-800 bg-slate-100 px-1.5 py-0.5 rounded">
                        {alert.complaint_code}
                      </span>
                      <span className="text-xs font-semibold text-slate-700">{alert.district}</span>
                      {alert.is_repeat && (
                        <span className="text-[10px] font-semibold px-1.5 py-0.5 rounded bg-rose-50 text-rose-700 border border-rose-200">
                          Repeat
                        </span>
                      )}
                    </div>
                    <p className="text-sm font-medium text-slate-900 mt-1 line-clamp-1">
                      {alert.title}
                    </p>
                    <p className="text-[11px] text-slate-500 mt-0.5 truncate">
                      {alert.department} • {alert.category}
                    </p>
                  </div>
                  <div className="flex flex-col items-end gap-1 shrink-0">
                    <StatusBadge value={alert.priority} />
                    <StatusBadge value={alert.status} />
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
