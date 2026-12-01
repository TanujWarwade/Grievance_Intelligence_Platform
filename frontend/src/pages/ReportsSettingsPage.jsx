import React, { useEffect, useState } from "react";
import { Download, FileJson, Lock, Settings, ShieldCheck } from "lucide-react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";

export default function ReportsSettingsPage() {
  const { permissions } = useAuth();
  const [settingsData, setSettingsData] = useState({ settings: [], governance_principles: [] });
  const [auditLogs, setAuditLogs] = useState([]);
  const [meta, setMeta] = useState({ districts: [], departments: [] });
  const [exportDist, setExportDist] = useState("");
  const [exportDept, setExportDept] = useState("");
  const [savingKey, setSavingKey] = useState("");
  const [draftValues, setDraftValues] = useState({});

  useEffect(() => {
    api.getComplaintsMeta().then(setMeta).catch(() => {});
    api
      .getSettings()
      .then((res) => {
        setSettingsData(res);
        const drafts = {};
        (res.settings || []).forEach((s) => {
          drafts[s.key] = s.value;
        });
        setDraftValues(drafts);
      })
      .catch(() => {});

    if (permissions.can_view_audit) {
      api
        .getAuditLogs({ limit: 40 })
        .then((res) => setAuditLogs(res.items || []))
        .catch(() => {});
    }
  }, [permissions.can_view_audit]);

  const handleSaveSetting = async (key) => {
    setSavingKey(key);
    try {
      await api.updateSetting(key, draftValues[key]);
      const updated = await api.getSettings();
      setSettingsData(updated);
      if (permissions.can_view_audit) {
        const logs = await api.getAuditLogs({ limit: 40 });
        setAuditLogs(logs.items || []);
      }
    } catch (err) {
      alert(err.message);
    } finally {
      setSavingKey("");
    }
  };

  return (
    <div className="space-y-6">
      {/* Reports Export Card */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-card p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="text-base font-bold text-navy-900">Sanitized Grievance Intelligence Reports</h3>
            <p className="text-xs text-slate-500">
              Export anonymized synthetic departmental data with citizen identities protected
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <select
              aria-label="Filter export by district"
              value={exportDist}
              onChange={(e) => setExportDist(e.target.value)}
              className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs"
            >
              <option value="">All Districts</option>
              {meta.districts.map((d) => (
                <option key={d} value={d}>{d}</option>
              ))}
            </select>
            <select
              aria-label="Filter export by department"
              value={exportDept}
              onChange={(e) => setExportDept(e.target.value)}
              className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs"
            >
              <option value="">All Departments</option>
              {meta.departments.map((d) => (
                <option key={d} value={d}>{d}</option>
              ))}
            </select>
            <button
              onClick={() => api.downloadReport("csv", { district: exportDist, department: exportDept })}
              className="inline-flex items-center gap-1.5 rounded-lg bg-navy-900 hover:bg-navy-800 text-white px-3.5 py-2 text-xs font-semibold"
            >
              <Download className="w-3.5 h-3.5" /> Export CSV
            </button>
            <button
              onClick={() => api.downloadReport("json", { district: exportDist, department: exportDept })}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 hover:bg-slate-50 text-navy-900 px-3.5 py-2 text-xs font-semibold"
            >
              <FileJson className="w-3.5 h-3.5" /> Export JSON
            </button>
          </div>
        </div>
      </div>

      {/* Governance & AI Parameters */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        <div className="xl:col-span-5 bg-white rounded-xl border border-slate-200 shadow-card p-6 space-y-4">
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-5 h-5 text-emerald-600" />
            <h4 className="text-base font-bold text-navy-900">Governance & Ethical AI Guardrails</h4>
          </div>
          <ul className="space-y-2.5 text-xs text-slate-700">
            {(settingsData.governance_principles || []).map((p, idx) => (
              <li key={idx} className="flex items-start gap-2.5 rounded-lg bg-slate-50 border border-slate-200 p-3">
                <Lock className="w-3.5 h-3.5 text-navy-700 shrink-0 mt-0.5" />
                <span>{p}</span>
              </li>
            ))}
          </ul>
        </div>

        <div className="xl:col-span-7 bg-white rounded-xl border border-slate-200 shadow-card p-6 space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Settings className="w-5 h-5 text-navy-700" />
              <h4 className="text-base font-bold text-navy-900">Platform AI & Privacy Configuration</h4>
            </div>
            {!permissions.can_edit_settings && (
              <span className="text-[11px] px-2 py-0.5 rounded bg-slate-100 text-slate-600">
                Editable by State Nodal Officer only
              </span>
            )}
          </div>

          <div className="divide-y divide-slate-100">
            {(settingsData.settings || []).map((s) => (
              <div key={s.key} className="py-3 flex flex-wrap items-center justify-between gap-3">
                <div className="max-w-md">
                  <p className="font-mono text-xs font-bold text-navy-900">{s.key}</p>
                  <p className="text-xs text-slate-500 mt-0.5">{s.description}</p>
                </div>
                <div className="flex items-center gap-2">
                  <input
                    aria-label={`Setting value for ${s.key}`}
                    disabled={!permissions.can_edit_settings}
                    value={draftValues[s.key] ?? s.value}
                    onChange={(e) => setDraftValues({ ...draftValues, [s.key]: e.target.value })}
                    className="w-28 rounded-lg border border-slate-300 px-2.5 py-1.5 font-mono text-xs disabled:bg-slate-100"
                  />
                  {permissions.can_edit_settings && (
                    <button
                      onClick={() => handleSaveSetting(s.key)}
                      disabled={savingKey === s.key}
                      className="rounded-lg bg-navy-900 hover:bg-navy-800 text-white px-3 py-1.5 text-xs font-semibold"
                    >
                      {savingKey === s.key ? "Saving..." : "Save"}
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Audit Logs */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-card overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-200 flex items-center justify-between">
          <div>
            <h4 className="text-base font-bold text-navy-900">Security & Governance Audit Logs</h4>
            <p className="text-xs text-slate-500">
              Tamper-evident record of logins, complaint edits, AI recomputations, and report exports
            </p>
          </div>
        </div>

        {!permissions.can_view_audit ? (
          <p className="p-6 text-xs text-slate-500">
            Audit logs are restricted to State Nodal Officers, District Collectors, and Governance Auditors.
          </p>
        ) : (
          <div tabIndex={0} aria-label="Security and governance audit logs table" className="overflow-x-auto focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-navy-700">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="bg-slate-50 text-slate-600 uppercase border-b border-slate-200">
                  <th className="py-2.5 px-4">Timestamp</th>
                  <th className="py-2.5 px-4">Actor</th>
                  <th className="py-2.5 px-4">Role</th>
                  <th className="py-2.5 px-4">Action</th>
                  <th className="py-2.5 px-4">Resource</th>
                  <th className="py-2.5 px-4">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {auditLogs.map((log) => (
                  <tr key={log.id} className="hover:bg-slate-50">
                    <td className="py-2.5 px-4 font-mono text-[11px] text-slate-500 whitespace-nowrap">
                      {new Date(log.created_at).toLocaleString("en-IN")}
                    </td>
                    <td className="py-2.5 px-4 font-semibold text-navy-900">{log.actor_username}</td>
                    <td className="py-2.5 px-4 text-slate-600">{log.actor_role}</td>
                    <td className="py-2.5 px-4">
                      <span className="font-mono text-[11px] font-semibold px-2 py-0.5 rounded bg-navy-900/5 text-navy-900">
                        {log.action}
                      </span>
                    </td>
                    <td className="py-2.5 px-4 font-mono text-[11px] text-slate-700">
                      {log.resource_type} {log.resource_id ? `(${log.resource_id})` : ""}
                    </td>
                    <td className="py-2.5 px-4 text-slate-600">{log.details}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
