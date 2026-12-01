import React, { useEffect, useState } from "react";
import { Flame, Layers, MapPinned } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../api/client";
import MpDistrictMap from "../components/MpDistrictMap";

export default function DistrictAnalyticsPage() {
  const [geoData, setGeoData] = useState({ districts: [], hotspot_count: 0, district_count: 16 });
  const [departments, setDepartments] = useState([]);
  const [department, setDepartment] = useState("");
  const [mapMode, setMapMode] = useState("hotspot");
  const [selectedDistrict, setSelectedDistrict] = useState(null);
  const [loading, setLoading] = useState(true);

  const loadGeo = async (dept = department) => {
    setLoading(true);
    try {
      const [res, meta] = await Promise.all([
        api.getDistrictAnalytics(dept),
        departments.length ? Promise.resolve({ departments }) : api.getComplaintsMeta(),
      ]);
      setGeoData(res);
      if (!departments.length) setDepartments(meta.departments || []);
      if (res.districts?.length) {
        setSelectedDistrict((prev) => {
          if (prev) {
            return res.districts.find((d) => d.district === prev.district) || res.districts[0];
          }
          return res.districts[0];
        });
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadGeo("");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div className="space-y-6">
      {/* Controls Bar */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-card p-4 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-lg bg-navy-900 text-white flex items-center justify-center">
            <MapPinned className="w-5 h-5" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-navy-900">
              Madhya Pradesh Geographical Intelligence ({geoData.district_count} Districts)
            </h3>
            <p className="text-xs text-slate-500">
              {geoData.hotspot_count} active recurring-issue hotspots detected in current filter
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-1">
            {[
              { id: "hotspot", label: "Hotspots" },
              { id: "distribution", label: "Density" },
              { id: "repeat", label: "Repeat Rate" },
              { id: "department", label: "By Dept" },
            ].map((m) => (
              <button
                key={m.id}
                onClick={() => setMapMode(m.id)}
                className={`px-3 py-1 rounded-md text-xs font-semibold transition-all ${
                  mapMode === m.id
                    ? "bg-navy-900 text-white shadow-sm"
                    : "text-slate-600 hover:text-navy-900"
                }`}
              >
                {m.label}
              </button>
            ))}
          </div>

          <select
            aria-label="Filter district analytics by department"
            value={department}
            onChange={(e) => {
              setDepartment(e.target.value);
              loadGeo(e.target.value);
            }}
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium"
          >
            <option value="">All MP Departments</option>
            {departments.map((d) => (
              <option key={d} value={d}>{d}</option>
            ))}
          </select>
        </div>
      </div>

      {/* Map + District Inspector */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        <div className="xl:col-span-7 bg-white rounded-xl border border-slate-200 shadow-card p-4">
          <MpDistrictMap
            districts={geoData.districts}
            selectedDistrict={selectedDistrict}
            onSelectDistrict={setSelectedDistrict}
            mode={mapMode}
          />
          <p className="mt-2.5 text-[11px] text-slate-500">
            Click any district marker on the Madhya Pradesh map to inspect regional department breakdowns and recurring categories.
          </p>
        </div>

        <div className="xl:col-span-5 bg-white rounded-xl border border-slate-200 shadow-card p-5 flex flex-col justify-between">
          {selectedDistrict ? (
            <div className="space-y-4">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                    {selectedDistrict.region} Region
                  </span>
                  <h4 className="text-xl font-extrabold text-navy-900">{selectedDistrict.district}</h4>
                </div>
                {selectedDistrict.is_hotspot ? (
                  <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-bold bg-rose-50 text-rose-700 border border-rose-200">
                    <Flame className="w-3.5 h-3.5" /> Hotspot Score {selectedDistrict.hotspot_score}
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
                    Score {selectedDistrict.hotspot_score}
                  </span>
                )}
              </div>

              <div className="grid grid-cols-4 gap-2 text-center rounded-xl bg-slate-50 border border-slate-200 p-3">
                <div>
                  <p className="text-[10px] uppercase text-slate-600 font-semibold">Total</p>
                  <p className="text-lg font-bold text-navy-900 tabular-nums">
                    {selectedDistrict.total_complaints}
                  </p>
                </div>
                <div>
                  <p className="text-[10px] uppercase text-slate-600 font-semibold">Pending</p>
                  <p className="text-lg font-bold text-amber-800 tabular-nums">
                    {selectedDistrict.pending_complaints}
                  </p>
                </div>
                <div>
                  <p className="text-[10px] uppercase text-slate-600 font-semibold">Repeat</p>
                  <p className="text-lg font-bold text-rose-700 tabular-nums">
                    {selectedDistrict.repeat_complaints}
                  </p>
                </div>
                <div>
                  <p className="text-[10px] uppercase text-slate-600 font-semibold">Resolved</p>
                  <p className="text-lg font-bold text-emerald-800 tabular-nums">
                    {selectedDistrict.resolution_pct}%
                  </p>
                </div>
              </div>

              <div>
                <p className="text-xs font-bold text-navy-900 mb-2 flex items-center gap-1.5">
                  <Layers className="w-3.5 h-3.5 text-navy-700" />
                  Department-Wise Regional Problem Load
                </p>
                <div className="h-44">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={selectedDistrict.department_breakdown || []}
                      layout="vertical"
                      margin={{ top: 0, right: 14, left: 0, bottom: 0 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis type="number" tick={{ fontSize: 10 }} />
                      <YAxis
                        dataKey="short_name"
                        type="category"
                        width={95}
                        tick={{ fontSize: 10, fill: "#334155" }}
                      />
                      <Tooltip contentStyle={{ fontSize: "12px", borderRadius: "8px" }} />
                      <Bar dataKey="count" name="Complaints" fill="#1b3668" radius={[0, 4, 4, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div>
                <p className="text-xs font-bold text-navy-900 mb-1.5">Top Recurring Issue Categories</p>
                <div className="space-y-1.5">
                  {(selectedDistrict.top_categories || []).map((cat) => (
                    <div
                      key={cat.category}
                      className="flex items-center justify-between text-xs bg-slate-50 border border-slate-200 rounded-lg px-3 py-1.5"
                    >
                      <span className="font-medium text-slate-700">{cat.category}</span>
                      <span className="font-mono font-bold text-navy-900">{cat.count} cases</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          ) : (
            <p className="text-sm text-slate-500 py-12 text-center">
              {loading ? "Loading regional intelligence..." : "Select a district on the map."}
            </p>
          )}
        </div>
      </div>

      {/* District Summary Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-card overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
          <h4 className="text-sm font-bold text-navy-900">District Hotspot & Density Ranking</h4>
          <span className="text-xs text-slate-500">Click any row to focus map</span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="bg-slate-50 text-slate-600 uppercase tracking-wider border-b border-slate-200">
                <th className="py-2.5 px-4">District</th>
                <th className="py-2.5 px-4">Region</th>
                <th className="py-2.5 px-4">Total</th>
                <th className="py-2.5 px-4">Repeat Rate</th>
                <th className="py-2.5 px-4">Resolution %</th>
                <th className="py-2.5 px-4">Dominant Department</th>
                <th className="py-2.5 px-4">Hotspot Score</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {geoData.districts.map((d) => (
                <tr
                  key={d.district}
                  tabIndex={0}
                  onClick={() => setSelectedDistrict(d)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" || e.key === " ") {
                      e.preventDefault();
                      setSelectedDistrict(d);
                    }
                  }}
                  className={`cursor-pointer hover:bg-indigo-50/40 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-navy-700 ${
                    selectedDistrict?.district === d.district ? "bg-indigo-50/70" : ""
                  }`}
                >
                  <td className="py-2.5 px-4 font-bold text-navy-900">{d.district}</td>
                  <td className="py-2.5 px-4 text-slate-600">{d.region}</td>
                  <td className="py-2.5 px-4 font-mono font-semibold">{d.total_complaints}</td>
                  <td className="py-2.5 px-4 font-mono text-rose-700 font-semibold">{d.repeat_rate_pct}%</td>
                  <td className="py-2.5 px-4 font-mono text-emerald-700 font-semibold">{d.resolution_pct}%</td>
                  <td className="py-2.5 px-4 text-slate-700">{d.dominant_department}</td>
                  <td className="py-2.5 px-4">
                    <span
                      className={`font-mono font-bold px-2 py-0.5 rounded-full ${
                        d.is_hotspot
                          ? "bg-rose-50 text-rose-700 border border-rose-200"
                          : "bg-slate-100 text-slate-700"
                      }`}
                    >
                      {d.hotspot_score}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
