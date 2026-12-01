import React, { useEffect, useState } from "react";
import { NavLink, useLocation, useNavigate } from "react-router-dom";
import {
  Activity,
  BrainCircuit,
  CheckCircle2,
  ClipboardList,
  Compass,
  FileBarChart2,
  GitBranchPlus,
  LayoutDashboard,
  Lightbulb,
  LogOut,
  MapPinned,
  Menu,
  ShieldCheck,
  TrendingUp,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

const NAV_GROUPS = [
  {
    label: "Command & Operations",
    items: [
      { to: "/", label: "Main Dashboard", icon: LayoutDashboard },
      { to: "/complaints", label: "Complaint Management", icon: ClipboardList },
    ],
  },
  {
    label: "AI & Spatial Intelligence",
    items: [
      { to: "/analyzer", label: "AI Complaint Analyzer", icon: BrainCircuit },
      { to: "/root-causes", label: "Root Cause Intelligence", icon: GitBranchPlus },
      { to: "/districts", label: "District Analytics", icon: MapPinned },
      { to: "/predictive", label: "Predictive Analytics", icon: TrendingUp },
    ],
  },
  {
    label: "Action & Governance",
    items: [
      { to: "/recommendations", label: "AI Recommendations", icon: Lightbulb },
      { to: "/interventions", label: "Intervention Tracking", icon: CheckCircle2 },
      { to: "/reports-settings", label: "Reports & Settings", icon: FileBarChart2 },
    ],
  },
];

const PAGE_TITLES = {
  "/": "State Grievance Command Dashboard",
  "/complaints": "Complaint Management Registry",
  "/analyzer": "Bilingual AI Complaint Analyzer",
  "/root-causes": "AI Root Cause Intelligence",
  "/districts": "Madhya Pradesh District Analytics",
  "/predictive": "Predictive Trend & Risk Forecasting",
  "/recommendations": "AI Officer Recommendation Engine",
  "/interventions": "Preventive Intervention Tracking",
  "/reports-settings": "Reports, Audit Logs & Governance Settings",
};

const ROLE_LABELS = {
  state_admin: "State Nodal Officer",
  district_officer: "District Collector",
  department_analyst: "Department Analyst",
  governance_auditor: "Governance Auditor",
};

export default function Layout({ children }) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();

  const currentTitle = PAGE_TITLES[location.pathname] || "MP Grievance Intelligence";

  useEffect(() => {
    if (!mobileOpen) return;
    const onKeyDown = (e) => {
      if (e.key === "Escape") setMobileOpen(false);
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [mobileOpen]);

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  const SidebarContent = () => (
    <div className="flex flex-col h-full bg-gradient-to-b from-navy-950 via-navy-900 to-navy-950 text-slate-200 select-none">
      {/* Brand Header */}
      <div className="px-5 py-5 border-b border-white/10 flex items-center justify-between gap-3">
        <div className="flex items-center gap-3 min-w-0">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-amber-400 to-orange-500 text-navy-950 flex items-center justify-center shadow-lg shrink-0">
            <Compass className="w-5 h-5 stroke-[2.4]" />
          </div>
          <div className="min-w-0">
            <p className="text-[11px] font-semibold uppercase tracking-widest text-amber-400">
              Govt. of Madhya Pradesh
            </p>
            <h1 className="text-sm font-bold text-white leading-tight truncate">
              Grievance Intelligence
            </h1>
          </div>
        </div>
        <button
          onClick={() => setMobileOpen(false)}
          className="lg:hidden p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-white/10"
          aria-label="Close menu"
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      {/* Navigation Groups */}
      <nav aria-label="Primary navigation" className="flex-1 overflow-y-auto px-3 py-4 space-y-6">
        {NAV_GROUPS.map((group) => (
          <div key={group.label}>
            <p className="px-3 mb-2 text-[10px] font-semibold uppercase tracking-widest text-slate-400/90">
              {group.label}
            </p>
            <div className="space-y-1">
              {group.items.map((item) => {
                const Icon = item.icon;
                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    end={item.to === "/"}
                    onClick={() => setMobileOpen(false)}
                    className={({ isActive }) =>
                      `group flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400 ${
                        isActive
                          ? "bg-white/12 text-white shadow-sm border-l-[3px] border-amber-400 pl-[9px]"
                          : "text-slate-300 hover:text-white hover:bg-white/5"
                      }`
                    }
                  >
                    <Icon className="w-4 h-4 shrink-0 opacity-90" />
                    <span className="truncate">{item.label}</span>
                  </NavLink>
                );
              })}
            </div>
          </div>
        ))}
      </nav>

      {/* Governance Safeguard Footer */}
      <div className="p-4 border-t border-white/10 bg-navy-950/60">
        <div className="rounded-lg bg-white/5 border border-white/10 p-3 text-[11px] text-slate-300 space-y-1.5">
          <div className="flex items-center gap-1.5 text-emerald-300 font-semibold">
            <ShieldCheck className="w-3.5 h-3.5" />
            <span>Human-in-the-Loop Active</span>
          </div>
          <p className="text-slate-400 leading-relaxed">
            Synthetic demo data • PII masked • No automated punitive actions.
          </p>
        </div>

        {user && (
          <div className="mt-3 flex items-center justify-between gap-2 pt-2">
            <div className="min-w-0">
              <p className="text-xs font-semibold text-white truncate">{user.full_name}</p>
              <p className="text-[11px] text-amber-300/90 truncate">
                {ROLE_LABELS[user.role] || user.role}
              </p>
            </div>
            <button
              onClick={handleLogout}
              title="Sign Out"
              className="p-2 rounded-lg text-slate-300 hover:text-white hover:bg-white/10 transition-colors shrink-0"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        )}
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-[#F4F6FA]">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 focus:rounded-lg focus:bg-amber-400 focus:px-4 focus:py-2 focus:text-xs focus:font-bold focus:text-navy-950 focus:shadow-lg"
      >
        Skip to main content
      </a>
      {/* Desktop Fixed Sidebar */}
      <aside className="hidden lg:block w-64 shrink-0 sticky top-0 h-screen z-30 shadow-xl">
        <SidebarContent />
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div
            className="fixed inset-0 bg-navy-950/60 backdrop-blur-sm"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative w-72 max-w-[85vw] h-full shadow-2xl z-10">
            <SidebarContent />
          </aside>
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Utility Header */}
        <header className="sticky top-0 z-20 bg-white/95 backdrop-blur border-b border-slate-200 px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 min-w-0">
            <button
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-2 rounded-lg border border-slate-200 text-navy-900 hover:bg-slate-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-navy-700"
              aria-label="Open navigation"
              aria-expanded={mobileOpen}
            >
              <Menu className="w-5 h-5" />
            </button>
            <div className="min-w-0">
              <h2 className="text-base sm:text-lg font-bold text-navy-900 truncate">
                {currentTitle}
              </h2>
              <p className="hidden sm:block text-xs text-slate-500 truncate">
                Grievance Root-Cause Intelligence & Repeat-Complaint Prevention System
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2.5 shrink-0">
            <span className="hidden md:inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-indigo-50 text-indigo-700 border border-indigo-200">
              <Activity className="w-3.5 h-3.5" />
              AI Decision Support
            </span>
            <span className="hidden xl:inline-flex items-center px-2.5 py-1 rounded-full text-xs font-medium bg-slate-100 text-slate-700 border border-slate-200">
              Synthetic MP Demo Dataset
            </span>
            {user && (
              <div className="flex items-center gap-2 pl-2 border-l border-slate-200">
                <div className="w-8 h-8 rounded-full bg-navy-900 text-white text-xs font-bold flex items-center justify-center">
                  {user.full_name
                    .split(" ")
                    .slice(0, 2)
                    .map((n) => n[0])
                    .join("")}
                </div>
                <div className="hidden sm:block text-right">
                  <p className="text-xs font-semibold text-navy-900 leading-none">{user.username}</p>
                  <p className="text-[11px] text-slate-500 mt-0.5">{user.assigned_district}</p>
                </div>
              </div>
            )}
          </div>
        </header>

        <main id="main-content" tabIndex={-1} className="flex-1 px-4 sm:px-6 lg:px-8 py-6 max-w-[1600px] w-full mx-auto focus:outline-none">
          {children}
        </main>
      </div>
    </div>
  );
}
