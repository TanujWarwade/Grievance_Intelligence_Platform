import React, { useEffect, useState } from "react";
import {
  ArrowUpDown,
  ChevronLeft,
  ChevronRight,
  Eye,
  Plus,
  Search,
  Shield,
  Trash2,
  X,
} from "lucide-react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";
import StatusBadge from "../components/StatusBadge";

export default function ComplaintsPage() {
  const { permissions } = useAuth();
  const [meta, setMeta] = useState({ districts: [], departments: [], categories: [], statuses: [], priorities: [] });
  const [result, setResult] = useState({ items: [], total: 0, page: 1, page_size: 12, total_pages: 1 });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // Query state
  const [q, setQ] = useState("");
  const [district, setDistrict] = useState("");
  const [department, setDepartment] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [priority, setPriority] = useState("");
  const [repeatOnly, setRepeatOnly] = useState(false);
  const [sortBy, setSortBy] = useState("submitted_at");
  const [sortDir, setSortDir] = useState("desc");
  const [page, setPage] = useState(1);

  // Modals
  const [selected, setSelected] = useState(null);
  const [showCreate, setShowCreate] = useState(false);
  const [creating, setCreating] = useState(false);
  const [form, setForm] = useState({
    title: "",
    description: "",
    district: "Bhopal",
    block_ward: "Ward 14 Kolar",
    department: "",
    priority: "",
  });

  const fetchComplaints = async (targetPage = page) => {
    setLoading(true);
    setError("");
    try {
      const res = await api.getComplaints({
        q,
        district,
        department,
        status: statusFilter,
        priority,
        is_repeat: repeatOnly ? true : undefined,
        sort_by: sortBy,
        sort_dir: sortDir,
        page: targetPage,
        page_size: 12,
      });
      setResult(res);
    } catch (err) {
      setError(err.message || "Failed to load complaints");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    api.getComplaintsMeta().then(setMeta).catch(() => {});
  }, []);

  useEffect(() => {
    const timer = setTimeout(() => {
      fetchComplaints(page);
    }, 250);
    return () => clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [q, district, department, statusFilter, priority, repeatOnly, sortBy, sortDir, page]);

  useEffect(() => {
    if (!selected && !showCreate) return;
    const onKeyDown = (e) => {
      if (e.key === "Escape") {
        setSelected(null);
        setShowCreate(false);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [selected, showCreate]);

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    setPage(1);
    fetchComplaints(1);
  };

  const handleStatusChange = async (id, newStatus) => {
    try {
      const updated = await api.updateComplaint(id, { status: newStatus });
      setResult((prev) => ({
        ...prev,
        items: prev.items.map((item) => (item.id === id ? updated : item)),
      }));
      if (selected && selected.id === id) setSelected(updated);
    } catch (err) {
      setError(err.message || "Failed to update status");
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm("Remove this complaint record? Action will be recorded in audit logs.")) return;
    try {
      await api.deleteComplaint(id);
      setSelected(null);
      fetchComplaints(page);
    } catch (err) {
      setError(err.message || "Failed to delete complaint");
    }
  };

  const handleCreateSubmit = async (e) => {
    e.preventDefault();
    setCreating(true);
    setError("");
    try {
      const payload = {
        title: form.title,
        description: form.description,
        district: form.district,
        block_ward: form.block_ward,
        ...(form.department ? { department: form.department } : {}),
        ...(form.priority ? { priority: form.priority } : {}),
      };
      await api.createComplaint(payload);
      setShowCreate(false);
      setForm({
        title: "",
        description: "",
        district: "Bhopal",
        block_ward: "Ward 14 Kolar",
        department: "",
        priority: "",
      });
      setPage(1);
      fetchComplaints(1);
    } catch (err) {
      setError(err.message || "Failed to create complaint");
    } finally {
      setCreating(false);
    }
  };

  const toggleSort = (col) => {
    if (sortBy === col) {
      setSortDir((d) => (d === "desc" ? "asc" : "desc"));
    } else {
      setSortBy(col);
      setSortDir("desc");
    }
  };

  return (
    <div className="space-y-5">
      {/* Top Toolbar */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-card p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <form onSubmit={handleSearchSubmit} className="flex-1 min-w-[260px] flex gap-2">
            <div className="relative flex-1">
              <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                aria-label="Search grievances"
                value={q}
                onChange={(e) => {
                  setQ(e.target.value);
                  setPage(1);
                }}
                placeholder="Search ID, Hindi/English description, district, ward, or category..."
                className="w-full rounded-lg border border-slate-300 pl-9 pr-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-navy-700"
              />
            </div>
            <button
              type="submit"
              className="rounded-lg bg-navy-900 hover:bg-navy-800 text-white px-4 py-2 text-sm font-semibold"
            >
              Search
            </button>
          </form>

          {permissions.can_edit_complaints && (
            <button
              onClick={() => setShowCreate(true)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-amber-500 hover:bg-amber-600 text-navy-950 font-bold px-4 py-2 text-sm transition-colors shadow-sm"
            >
              <Plus className="w-4 h-4" />
              Log Grievance
            </button>
          )}
        </div>

        {/* Filter Row */}
        <div className="flex flex-wrap items-center gap-2.5 pt-1">
          <select
            aria-label="Filter by district"
            value={district}
            onChange={(e) => {
              setDistrict(e.target.value);
              setPage(1);
            }}
            className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-medium text-slate-700"
          >
            <option value="">All Districts</option>
            {meta.districts.map((d) => (
              <option key={d} value={d}>{d}</option>
            ))}
          </select>

          <select
            aria-label="Filter by department"
            value={department}
            onChange={(e) => {
              setDepartment(e.target.value);
              setPage(1);
            }}
            className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-medium text-slate-700"
          >
            <option value="">All Departments</option>
            {meta.departments.map((d) => (
              <option key={d} value={d}>{d}</option>
            ))}
          </select>

          <select
            aria-label="Filter by status"
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value);
              setPage(1);
            }}
            className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-medium text-slate-700"
          >
            <option value="">All Statuses</option>
            {meta.statuses.map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>

          <select
            aria-label="Filter by priority"
            value={priority}
            onChange={(e) => {
              setPriority(e.target.value);
              setPage(1);
            }}
            className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-medium text-slate-700"
          >
            <option value="">All Priorities</option>
            {meta.priorities.map((p) => (
              <option key={p} value={p}>{p}</option>
            ))}
          </select>

          <label className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-700 px-2.5 py-1.5 rounded-lg border border-slate-200 bg-slate-50 cursor-pointer">
            <input
              type="checkbox"
              checked={repeatOnly}
              onChange={(e) => {
                setRepeatOnly(e.target.checked);
                setPage(1);
              }}
              className="rounded border-slate-300 text-navy-900"
            />
            Repeat Complaints Only
          </label>

          <span className="ml-auto text-xs text-slate-500 font-medium tabular-nums">
            Showing {result.items.length} of {result.total} records
          </span>
        </div>
      </div>

      {error && (
        <div className="rounded-xl bg-rose-50 border border-rose-200 p-4 text-sm text-rose-700">
          {error}
        </div>
      )}

      {/* Registry Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-navy-950 text-slate-200 text-[11px] uppercase tracking-wider">
                <th className="py-3 px-4 font-semibold cursor-pointer" onClick={() => toggleSort("complaint_code")}>
                  <span className="inline-flex items-center gap-1">ID <ArrowUpDown className="w-3 h-3" /></span>
                </th>
                <th className="py-3 px-4 font-semibold">Complaint Description</th>
                <th className="py-3 px-4 font-semibold cursor-pointer" onClick={() => toggleSort("district")}>
                  <span className="inline-flex items-center gap-1">District <ArrowUpDown className="w-3 h-3" /></span>
                </th>
                <th className="py-3 px-4 font-semibold cursor-pointer" onClick={() => toggleSort("department")}>
                  <span className="inline-flex items-center gap-1">Department & Category <ArrowUpDown className="w-3 h-3" /></span>
                </th>
                <th className="py-3 px-4 font-semibold cursor-pointer" onClick={() => toggleSort("submitted_at")}>
                  <span className="inline-flex items-center gap-1">Submitted <ArrowUpDown className="w-3 h-3" /></span>
                </th>
                <th className="py-3 px-4 font-semibold cursor-pointer" onClick={() => toggleSort("priority")}>
                  <span className="inline-flex items-center gap-1">Priority <ArrowUpDown className="w-3 h-3" /></span>
                </th>
                <th className="py-3 px-4 font-semibold cursor-pointer" onClick={() => toggleSort("status")}>
                  <span className="inline-flex items-center gap-1">Status <ArrowUpDown className="w-3 h-3" /></span>
                </th>
                <th className="py-3 px-4 font-semibold text-right">Inspect</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-sm">
              {loading ? (
                <tr>
                  <td colSpan={8} className="py-12 text-center text-slate-600">
                    Loading complaints...
                  </td>
                </tr>
              ) : result.items.length === 0 ? (
                <tr>
                  <td colSpan={8} className="py-12 text-center text-slate-500">
                    No complaints match the selected filters.
                  </td>
                </tr>
              ) : (
                result.items.map((item) => (
                  <tr key={item.id} className="hover:bg-slate-50/80 transition-colors">
                    <td className="py-3 px-4 align-top">
                      <span className="font-mono text-xs font-bold text-navy-900 block">
                        {item.complaint_code}
                      </span>
                      <span className="font-mono text-[10px] text-slate-600">{item.citizen_ref}</span>
                      {item.is_repeat && (
                        <span className="mt-1 inline-block text-[10px] font-semibold px-1.5 py-0.5 rounded bg-rose-50 text-rose-700 border border-rose-200">
                          Repeat
                        </span>
                      )}
                    </td>
                    <td className="py-3 px-4 align-top max-w-xs">
                      <p className="font-semibold text-slate-900 line-clamp-1">{item.title}</p>
                      <p className="text-xs text-slate-600 mt-0.5 line-clamp-2">{item.description}</p>
                      <span className="inline-block mt-1 text-[10px] px-1.5 py-0.5 rounded bg-slate-100 text-slate-600 uppercase font-medium">
                        Lang: {item.language}
                      </span>
                    </td>
                    <td className="py-3 px-4 align-top whitespace-nowrap">
                      <p className="font-semibold text-slate-800">{item.district}</p>
                      <p className="text-xs text-slate-500">{item.block_ward}</p>
                    </td>
                    <td className="py-3 px-4 align-top max-w-[210px]">
                      <p className="text-xs font-semibold text-navy-800 truncate">{item.department}</p>
                      <p className="text-xs text-slate-600 mt-0.5">{item.category}</p>
                    </td>
                    <td className="py-3 px-4 align-top whitespace-nowrap text-xs text-slate-600 tabular-nums">
                      {new Date(item.submitted_at).toLocaleDateString("en-IN", {
                        day: "2-digit",
                        month: "short",
                        year: "numeric",
                      })}
                    </td>
                    <td className="py-3 px-4 align-top">
                      <StatusBadge value={item.priority} />
                    </td>
                    <td className="py-3 px-4 align-top">
                      {permissions.can_edit_complaints ? (
                        <select
                          aria-label={`Update status for ${item.complaint_code}`}
                          value={item.status}
                          onChange={(e) => handleStatusChange(item.id, e.target.value)}
                          className="rounded-lg border border-slate-200 bg-white px-2 py-1 text-xs font-semibold text-slate-800 focus:outline-none focus:ring-2 focus:ring-navy-700"
                        >
                          {meta.statuses.map((s) => (
                            <option key={s} value={s}>{s}</option>
                          ))}
                        </select>
                      ) : (
                        <StatusBadge value={item.status} />
                      )}
                    </td>
                    <td className="py-3 px-4 align-top text-right">
                      <button
                        onClick={() => setSelected(item)}
                        className="inline-flex items-center gap-1 rounded-lg border border-slate-200 hover:border-navy-700 hover:bg-navy-50 px-2.5 py-1 text-xs font-semibold text-navy-900"
                      >
                        <Eye className="w-3.5 h-3.5" /> View
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        <div className="px-4 py-3 border-t border-slate-200 bg-slate-50 flex items-center justify-between text-xs text-slate-600">
          <span>
            Page <b className="text-navy-900">{result.page}</b> of <b>{result.total_pages}</b>
          </span>
          <div className="flex items-center gap-2">
            <button
              disabled={page <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 font-medium disabled:opacity-40 hover:bg-slate-100"
            >
              <ChevronLeft className="w-3.5 h-3.5" /> Prev
            </button>
            <button
              disabled={page >= result.total_pages}
              onClick={() => setPage((p) => Math.min(result.total_pages, p + 1))}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 font-medium disabled:opacity-40 hover:bg-slate-100"
            >
              Next <ChevronRight className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      </div>

      {/* Create Complaint Modal */}
      {showCreate && (
        <div className="fixed inset-0 z-50 bg-navy-950/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl border border-slate-200 shadow-2xl w-full max-w-xl overflow-hidden">
            <div className="px-6 py-4 bg-navy-900 text-white flex items-center justify-between">
              <div>
                <h3 className="font-bold text-base">Log New Grievance (Auto AI Triage)</h3>
                <p className="text-xs text-slate-300">
                  Supports Hindi, English & Hinglish. Citizen PII is automatically masked.
                </p>
              </div>
              <button onClick={() => setShowCreate(false)} className="p-1 rounded-lg hover:bg-white/10">
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleCreateSubmit} className="p-6 space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Complaint Title *</label>
                <input
                  required
                  minLength={5}
                  value={form.title}
                  onChange={(e) => setForm({ ...form, title: e.target.value })}
                  placeholder="e.g. Irregular water supply or नल से गंदा पानी"
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">
                  Detailed Description (Hindi / English) *
                </label>
                <textarea
                  required
                  minLength={10}
                  rows={4}
                  value={form.description}
                  onChange={(e) => setForm({ ...form, description: e.target.value })}
                  placeholder="Describe the grievance. Any phone/ID numbers will be scrubbed automatically."
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">MP District *</label>
                  <select
                    value={form.district}
                    onChange={(e) => setForm({ ...form, district: e.target.value })}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  >
                    {meta.districts.map((d) => (
                      <option key={d} value={d}>{d}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Block / Ward</label>
                  <input
                    value={form.block_ward}
                    onChange={(e) => setForm({ ...form, block_ward: e.target.value })}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">
                    Department (Leave blank for AI auto-prediction)
                  </label>
                  <select
                    value={form.department}
                    onChange={(e) => setForm({ ...form, department: e.target.value })}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  >
                    <option value="">Auto-Detect via AI Classifier</option>
                    {meta.departments.map((d) => (
                      <option key={d} value={d}>{d}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">
                    Priority (Leave blank for AI score)
                  </label>
                  <select
                    value={form.priority}
                    onChange={(e) => setForm({ ...form, priority: e.target.value })}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  >
                    <option value="">Auto-Score via AI Sentiment</option>
                    {meta.priorities.map((p) => (
                      <option key={p} value={p}>{p}</option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="flex items-center justify-between pt-2">
                <span className="text-[11px] text-slate-500 flex items-center gap-1">
                  <Shield className="w-3.5 h-3.5 text-emerald-600" /> PII Auto-Redaction Enabled
                </span>
                <div className="flex gap-2">
                  <button
                    type="button"
                    onClick={() => setShowCreate(false)}
                    className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={creating}
                    className="rounded-lg bg-navy-900 hover:bg-navy-800 text-white px-4 py-2 text-sm font-semibold disabled:opacity-50"
                  >
                    {creating ? "Running AI Triage..." : "Submit Grievance"}
                  </button>
                </div>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Detail Inspector Modal */}
      {selected && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label={`Complaint details ${selected.complaint_code}`}
          className="fixed inset-0 z-50 bg-navy-950/60 backdrop-blur-sm flex items-center justify-center p-4"
        >
          <div className="bg-white rounded-2xl border border-slate-200 shadow-2xl w-full max-w-2xl overflow-hidden">
            <div className="px-6 py-4 bg-navy-900 text-white flex items-center justify-between">
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-mono text-xs bg-white/15 px-2 py-0.5 rounded">
                    {selected.complaint_code}
                  </span>
                  <span className="font-mono text-xs text-amber-300">{selected.citizen_ref}</span>
                </div>
                <h3 className="font-bold text-base mt-1">{selected.title}</h3>
              </div>
              <button
                type="button"
                aria-label="Close modal"
                onClick={() => setSelected(null)}
                className="p-1 rounded-lg hover:bg-white/10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
            <div className="p-6 space-y-4 max-h-[75vh] overflow-y-auto">
              <div className="flex flex-wrap gap-2">
                <StatusBadge value={selected.status} />
                <StatusBadge value={selected.priority} />
                {selected.is_repeat && (
                  <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-rose-50 text-rose-700 border border-rose-200">
                    Repeat / Near-Duplicate {selected.duplicate_of_code ? `of ${selected.duplicate_of_code}` : ""}
                  </span>
                )}
              </div>

              <div className="rounded-xl bg-slate-50 border border-slate-200 p-4">
                <p className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1">
                  Sanitized Grievance Text ({selected.language.toUpperCase()})
                </p>
                <p className="text-sm text-slate-800 leading-relaxed">{selected.description}</p>
              </div>

              <div className="grid sm:grid-cols-2 gap-3 text-xs">
                <div className="rounded-xl border border-slate-200 p-3.5 space-y-1">
                  <p className="text-slate-500 font-semibold uppercase">Jurisdiction & Service</p>
                  <p className="text-sm font-bold text-navy-900">
                    {selected.district} — {selected.block_ward}
                  </p>
                  <p className="text-slate-700">{selected.department}</p>
                  <p className="text-slate-500">Category: {selected.category}</p>
                </div>

                <div className="rounded-xl border border-indigo-200 bg-indigo-50/50 p-3.5 space-y-1">
                  <p className="text-indigo-700 font-semibold uppercase">AI Metadata (Decision Support)</p>
                  <p className="text-slate-800">
                    Predicted Dept: <b>{selected.ai_predicted_department}</b> (
                    {Math.round((selected.ai_confidence || 0.75) * 100)}%)
                  </p>
                  <p className="text-slate-700">
                    Sentiment: <b>{selected.sentiment_label}</b> ({selected.sentiment_score})
                  </p>
                  {selected.similarity_score && (
                    <p className="text-slate-700">
                      Similarity Score: <b>{Math.round(selected.similarity_score * 100)}%</b>
                    </p>
                  )}
                </div>
              </div>

              {selected.keywords?.length > 0 && (
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1.5">
                    Extracted NLP Keywords
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    {selected.keywords.map((kw) => (
                      <span
                        key={kw}
                        className="px-2.5 py-1 rounded-md text-xs font-medium bg-navy-900/5 text-navy-900 border border-navy-900/10"
                      >
                        {kw}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              <div className="pt-2 border-t border-slate-200 flex items-center justify-between">
                {permissions.can_delete_complaints ? (
                  <button
                    onClick={() => handleDelete(selected.id)}
                    className="inline-flex items-center gap-1.5 text-xs font-semibold text-rose-600 hover:text-rose-700"
                  >
                    <Trash2 className="w-4 h-4" /> Delete Record (Admin)
                  </button>
                ) : (
                  <span className="text-xs text-slate-600">Audit logged view</span>
                )}
                <button
                  onClick={() => setSelected(null)}
                  className="rounded-lg bg-navy-900 text-white px-4 py-2 text-xs font-semibold"
                >
                  Close
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
