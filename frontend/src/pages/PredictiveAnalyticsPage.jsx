import React, { useEffect, useState } from "react";
import { AlertTriangle, Flame, TrendingUp } from "lucide-react";
import {
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  Bar,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../api/client";
import AiDisclaimerBanner from "../components/AiDisclaimerBanner";

export default function PredictiveAnalyticsPage() {
  const [data, setData] = useState(null);
  const [meta, setMeta] = useState({ districts: [], departments: [] });
  const [district, setDistrict] = useState("");
  const [department, setDepartment] = useState("");
  const [loading, setLoading] = useState(true);

  const loadForecast = async (dist = district, dept = department) => {
    setLoading(true);
    try {
      const [predRes, metaRes] = await Promise.all([
        api.getPredictiveAnalytics({ district: dist, department: dept }),
        meta.districts.length ? Promise.resolve(meta) : api.getComplaintsMeta(),
      ]);
      setData(predRes);
      if (!meta.districts.length) setMeta(metaRes);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadForecast();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div className="space-y-6">
      <AiDisclaimerBanner
        variant="amber"
        title="Forecast Projections vs. Confirmed Historical Incidents"
        message={
          data?.methodology_note ||
          "Forecasts use trend fitting over historical grievance counts. Projected bars/lines represent statistical estimates and are explicitly separated from confirmed incidents."
        }
      />

      {/* Filter Bar */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-card p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <div className="w-9 h-9 rounded-lg bg-navy-900 text-white flex items-center justify-center">
            <TrendingUp className="w-5 h-5" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-navy-900">Emerging Trend & Risk Forecasting</h3>
            <p className="text-xs text-slate-500">
              Identifies accelerating categories and high-risk district service areas
            </p>
          </div>
        </div>

        <div className="flex flex-wrap gap-2">
          <select
            aria-label="Filter forecast by district"
            value={district}
            onChange={(e) => {
              setDistrict(e.target.value);
              loadForecast(e.target.value, department);
            }}
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium"
          >
            <option value="">All Districts</option>
            {meta.districts.map((d) => (
              <option key={d} value={d}>{d}</option>
            ))}
          </select>
          <select
            aria-label="Filter forecast by department"
            value={department}
            onChange={(e) => {
              setDepartment(e.target.value);
              loadForecast(district, e.target.value);
            }}
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium"
          >
            <option value="">All Departments</option>
            {meta.departments.map((d) => (
              <option key={d} value={d}>{d}</option>
            ))}
          </select>
        </div>
      </div>

      {/* Confirmed vs Forecast Chart */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-card p-5">
        <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
          <div>
            <h4 className="text-base font-bold text-navy-900">
              Confirmed Monthly Volume vs. 2-Month AI Forecast
            </h4>
            <p className="text-xs text-slate-500">
              Solid Navy = Confirmed historical incidents • Dashed Amber = AI Forecast projection (unconfirmed)
            </p>
          </div>
          <div className="flex items-center gap-3 text-xs">
            <span className="inline-flex items-center gap-1.5 font-semibold text-navy-900">
              <span className="w-3 h-3 rounded bg-navy-900 inline-block" /> Confirmed Actual
            </span>
            <span className="inline-flex items-center gap-1.5 font-semibold text-amber-800">
              <span className="w-3 h-3 rounded bg-amber-500 inline-block" /> AI Forecast
            </span>
          </div>
        </div>

        <div className="h-72">
          {loading ? (
            <div className="h-full flex items-center justify-center text-sm text-slate-600">
              Computing predictive trends...
            </div>
          ) : (
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={data?.monthly_series || []} margin={{ top: 10, right: 20, left: -10, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="month" tick={{ fontSize: 11, fill: "#475569" }} />
                <YAxis tick={{ fontSize: 11, fill: "#475569" }} />
                <Tooltip contentStyle={{ borderRadius: "10px", fontSize: "12px" }} />
                <Legend wrapperStyle={{ fontSize: "12px" }} />
                <Bar
                  dataKey="confirmed_count"
                  name="Confirmed Historical Count"
                  fill="#0b1933"
                  radius={[5, 5, 0, 0]}
                />
                <Bar
                  dataKey="forecast_count"
                  name="AI Forecast Projection (Estimate)"
                  fill="#f59e0b"
                  radius={[5, 5, 0, 0]}
                />
                <Line
                  type="monotone"
                  dataKey="forecast_count"
                  name="Projected Trajectory"
                  stroke="#d97706"
                  strokeDasharray="5 5"
                  strokeWidth={2}
                />
              </ComposedChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>

      {/* Trend Alerts + Increasing Categories */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        <div className="xl:col-span-5 bg-white rounded-xl border border-slate-200 shadow-card p-5 space-y-3">
          <h4 className="text-base font-bold text-navy-900 flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 text-amber-600" />
            AI Trend Alerts (Proactive Watch)
          </h4>
          <div className="space-y-3">
            {(data?.trend_alerts || []).map((alert) => (
              <div
                key={alert.alert_id}
                className="rounded-xl border border-amber-200 bg-amber-50/60 p-3.5 space-y-1"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-[11px] font-bold text-amber-800">
                    {alert.alert_id} • {alert.alert_type}
                  </span>
                  <span
                    className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
                      alert.severity === "High"
                        ? "bg-rose-600 text-white"
                        : "bg-amber-200 text-amber-900"
                    }`}
                  >
                    {alert.severity}
                  </span>
                </div>
                <p className="text-sm font-bold text-navy-900">{alert.title}</p>
                <p className="text-xs text-slate-700 leading-relaxed">{alert.summary}</p>
              </div>
            ))}
          </div>
        </div>

        <div className="xl:col-span-7 space-y-6">
          {/* Increasing Categories */}
          <div className="bg-white rounded-xl border border-slate-200 shadow-card overflow-hidden">
            <div className="px-5 py-3.5 border-b border-slate-200">
              <h4 className="text-sm font-bold text-navy-900">Increasing Complaint Categories</h4>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="bg-slate-50 text-slate-600 uppercase border-b border-slate-200">
                    <th className="py-2.5 px-4">Category</th>
                    <th className="py-2.5 px-4">Confirmed Total</th>
                    <th className="py-2.5 px-4">Growth Rate</th>
                    <th className="py-2.5 px-4">Next-Mo Forecast</th>
                    <th className="py-2.5 px-4">Signal</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {(data?.increasing_categories || []).map((c) => (
                    <tr key={c.category}>
                      <td className="py-2.5 px-4 font-semibold text-navy-900">{c.category}</td>
                      <td className="py-2.5 px-4 font-mono">{c.confirmed_total}</td>
                      <td className="py-2.5 px-4 font-mono font-bold text-rose-600">+{c.growth_rate_pct}%</td>
                      <td className="py-2.5 px-4 font-mono text-amber-700 font-semibold">
                        ~{c.forecast_next_month} (est.)
                      </td>
                      <td className="py-2.5 px-4">
                        <span className="px-2 py-0.5 rounded-full bg-amber-50 text-amber-800 border border-amber-200 font-semibold">
                          {c.trend_status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Potentially High-Risk Areas */}
          <div className="bg-white rounded-xl border border-slate-200 shadow-card overflow-hidden">
            <div className="px-5 py-3.5 border-b border-slate-200 flex items-center gap-2">
              <Flame className="w-4 h-4 text-rose-600" />
              <h4 className="text-sm font-bold text-navy-900">Potentially High-Risk Service Areas (Forecast Watch)</h4>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="bg-slate-50 text-slate-600 uppercase border-b border-slate-200">
                    <th className="py-2.5 px-4">District</th>
                    <th className="py-2.5 px-4">Department</th>
                    <th className="py-2.5 px-4">Repeat Rate</th>
                    <th className="py-2.5 px-4">Risk Score</th>
                    <th className="py-2.5 px-4">Forecast Label</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {(data?.high_risk_areas || []).map((a, idx) => (
                    <tr key={`${a.district}-${idx}`}>
                      <td className="py-2.5 px-4 font-bold text-navy-900">{a.district}</td>
                      <td className="py-2.5 px-4 text-slate-700">{a.department}</td>
                      <td className="py-2.5 px-4 font-mono text-rose-600">{a.repeat_rate_pct}%</td>
                      <td className="py-2.5 px-4 font-mono font-bold text-navy-900">
                        {a.predicted_risk_score}/100
                      </td>
                      <td className="py-2.5 px-4">
                        <span className="px-2 py-0.5 rounded-full bg-rose-50 text-rose-700 border border-rose-200 font-semibold">
                          {a.risk_level}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
