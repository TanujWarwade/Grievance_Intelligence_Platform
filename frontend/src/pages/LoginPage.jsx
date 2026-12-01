import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  BrainCircuit,
  Compass,
  Lock,
  MapPinned,
  ShieldCheck,
  UserCheck,
} from "lucide-react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";

export default function LoginPage() {
  const [username, setUsername] = useState(import.meta.env.DEV ? "state.nodal" : "");
  const [password, setPassword] = useState(import.meta.env.DEV ? "MpGov@2026" : "");
  const [demoAccounts, setDemoAccounts] = useState([]);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const { login, user } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    if (user) {
      navigate("/", { replace: true });
    }
  }, [user, navigate]);

  useEffect(() => {
    api
      .demoAccounts()
      .then((res) => setDemoAccounts(res.accounts || []))
      .catch(() => {});
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await login(username, password);
      navigate("/", { replace: true });
    } catch (err) {
      setError(err.message || "Authentication failed");
    } finally {
      setSubmitting(false);
    }
  };

  const handleDemoSelect = async (acct) => {
    setUsername(acct.username);
    setError("");
    if (!acct.demo_pass) {
      setPassword("");
      const pwdInput = document.getElementById("login-password");
      if (pwdInput) pwdInput.focus();
      return;
    }
    setPassword(acct.demo_pass);
    setSubmitting(true);
    try {
      await login(acct.username, acct.demo_pass);
      navigate("/", { replace: true });
    } catch (err) {
      setError(err.message || "Demo sign-in failed");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen grid lg:grid-cols-12 bg-[#F4F6FA]">
      {/* Left Executive Navy Hero */}
      <div className="lg:col-span-7 bg-gradient-to-br from-navy-950 via-navy-900 to-navy-800 text-white p-8 sm:p-12 lg:p-16 flex flex-col justify-between relative overflow-hidden">
        <div className="absolute -right-24 -top-24 w-96 h-96 rounded-full bg-amber-500/10 blur-3xl pointer-events-none" />
        <div className="absolute -left-24 bottom-0 w-96 h-96 rounded-full bg-sky-500/10 blur-3xl pointer-events-none" />

        <div className="relative z-10">
          <div className="inline-flex items-center gap-3 px-3.5 py-2 rounded-xl bg-white/10 border border-white/15 backdrop-blur">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-amber-400 to-orange-500 text-navy-950 flex items-center justify-center">
              <Compass className="w-5 h-5 stroke-[2.4]" />
            </div>
            <div>
              <p className="text-[10px] uppercase tracking-widest text-amber-300 font-semibold">
                Government of Madhya Pradesh • Prototype Command Portal
              </p>
              <p className="text-xs font-semibold text-white">
                State Public Grievance & Preventive Intelligence Cell
              </p>
            </div>
          </div>

          <h1 className="mt-10 text-3xl sm:text-4xl lg:text-[42px] font-extrabold leading-tight tracking-tight">
            Grievance Root-Cause Intelligence & Repeat-Complaint Prevention
          </h1>
          <p className="mt-4 text-slate-300 text-base sm:text-lg max-w-2xl leading-relaxed">
            Move beyond ticket routing. Analyze bilingual Hindi & English grievances, cluster
            recurring service-delivery failures across Madhya Pradesh districts, forecast emerging
            hotspots, and track preventive departmental interventions.
          </p>

          <div className="mt-10 grid sm:grid-cols-3 gap-4">
            <div className="rounded-xl bg-white/8 border border-white/10 p-4">
              <BrainCircuit className="w-5 h-5 text-amber-400 mb-2" />
              <p className="text-sm font-semibold">Bilingual AI & Clustering</p>
              <p className="text-xs text-slate-300 mt-1">
                Hindi, Hinglish & English NLP with explainable root-cause hypotheses.
              </p>
            </div>
            <div className="rounded-xl bg-white/8 border border-white/10 p-4">
              <MapPinned className="w-5 h-5 text-sky-400 mb-2" />
              <p className="text-sm font-semibold">MP District Geo-Map</p>
              <p className="text-xs text-slate-300 mt-1">
                Interactive hotspot density & department regional intelligence across 16 districts.
              </p>
            </div>
            <div className="rounded-xl bg-white/8 border border-white/10 p-4">
              <ShieldCheck className="w-5 h-5 text-emerald-400 mb-2" />
              <p className="text-sm font-semibold">Strict Governance</p>
              <p className="text-xs text-slate-300 mt-1">
                PII masking, audit logs, synthetic data, and zero automated punitive triggers.
              </p>
            </div>
          </div>
        </div>

        <div className="relative z-10 mt-10 pt-6 border-t border-white/10 flex flex-wrap items-center justify-between gap-4 text-xs text-slate-400">
          <span>Demo Platform • 100% Anonymized Synthetic Dataset</span>
          <span>Powered by FastAPI, Scikit-learn, React & Leaflet</span>
        </div>
      </div>

      {/* Right Sign-In Panel */}
      <div className="lg:col-span-5 flex items-center justify-center p-6 sm:p-10">
        <div className="w-full max-w-md bg-white rounded-2xl border border-slate-200 shadow-elevated p-7 sm:p-8">
          <div className="flex items-center gap-2.5 text-navy-900">
            <Lock className="w-5 h-5 text-navy-700" />
            <h2 className="text-xl font-bold">Officer Portal Sign In</h2>
          </div>
          <p className="text-sm text-slate-500 mt-1">
            Role-based access control with full action audit logging.
          </p>

          {error && (
            <div role="alert" className="mt-4 rounded-lg bg-rose-50 border border-rose-200 px-3.5 py-2.5 text-xs font-medium text-rose-700">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div>
              <label htmlFor="login-username" className="block text-xs font-semibold uppercase tracking-wider text-slate-600 mb-1.5">
                Officer Username
              </label>
              <input
                id="login-username"
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                required
                autoComplete="username"
                className="w-full rounded-lg border border-slate-300 px-3.5 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-navy-700 focus:border-navy-700"
                placeholder="e.g. state.nodal"
              />
            </div>

            <div>
              <label htmlFor="login-password" className="block text-xs font-semibold uppercase tracking-wider text-slate-600 mb-1.5">
                Password
              </label>
              <input
                id="login-password"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                autoComplete="current-password"
                className="w-full rounded-lg border border-slate-300 px-3.5 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-navy-700 focus:border-navy-700"
                placeholder="Enter password"
              />
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full rounded-lg bg-navy-900 hover:bg-navy-800 text-white font-semibold py-2.5 text-sm transition-colors disabled:opacity-60"
            >
              {submitting ? "Authenticating..." : "Sign In to Command Platform"}
            </button>
          </form>

          {/* One-Click Demo Role Cards */}
          <div className="mt-7 pt-6 border-t border-slate-200">
            <div className="flex items-center justify-between mb-3">
              <span className="text-xs font-semibold uppercase tracking-wider text-slate-500 flex items-center gap-1.5">
                <UserCheck className="w-3.5 h-3.5 text-navy-700" />
                Quick Role Demo Access
              </span>
              <span className="text-[11px] text-slate-600">Click to sign in</span>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
              {demoAccounts.map((acct) => (
                <button
                  key={acct.username}
                  type="button"
                  disabled={submitting}
                  onClick={() => handleDemoSelect(acct)}
                  className="text-left rounded-xl border border-slate-200 hover:border-navy-600 hover:bg-slate-50 p-3 transition-all group"
                >
                  <p className="text-xs font-bold text-navy-900 group-hover:text-navy-700 truncate">
                    {acct.label}
                  </p>
                  <p className="text-[11px] text-slate-600 mt-0.5 truncate">{acct.scope}</p>
                  <p className="text-[10px] font-mono text-slate-600 mt-1">{acct.username}</p>
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
