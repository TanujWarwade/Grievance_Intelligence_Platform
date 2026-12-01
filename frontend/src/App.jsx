import React, { Suspense, lazy } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext";
import ErrorBoundary from "./components/ErrorBoundary";
import Layout from "./components/Layout";

const LoginPage = lazy(() => import("./pages/LoginPage"));
const DashboardPage = lazy(() => import("./pages/DashboardPage"));
const ComplaintsPage = lazy(() => import("./pages/ComplaintsPage"));
const AiAnalyzerPage = lazy(() => import("./pages/AiAnalyzerPage"));
const RootCausePage = lazy(() => import("./pages/RootCausePage"));
const DistrictAnalyticsPage = lazy(() => import("./pages/DistrictAnalyticsPage"));
const PredictiveAnalyticsPage = lazy(() => import("./pages/PredictiveAnalyticsPage"));
const RecommendationsPage = lazy(() => import("./pages/RecommendationsPage"));
const InterventionsPage = lazy(() => import("./pages/InterventionsPage"));
const ReportsSettingsPage = lazy(() => import("./pages/ReportsSettingsPage"));

function PageLoader() {
  return (
    <div
      role="status"
      aria-live="polite"
      className="min-h-[60vh] flex items-center justify-center text-navy-900 font-semibold text-sm"
    >
      Loading module...
    </div>
  );
}

function ProtectedLayout({ children }) {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div
        role="status"
        aria-live="polite"
        className="min-h-screen flex items-center justify-center bg-[#F4F6FA] text-navy-900 font-semibold text-sm"
      >
        Initializing MP Grievance Intelligence Platform...
      </div>
    );
  }
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  return (
    <Layout>
      <Suspense fallback={<PageLoader />}>{children}</Suspense>
    </Layout>
  );
}

export default function App() {
  return (
    <ErrorBoundary>
      <AuthProvider>
        <Suspense fallback={<PageLoader />}>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/" element={<ProtectedLayout><DashboardPage /></ProtectedLayout>} />
            <Route path="/complaints" element={<ProtectedLayout><ComplaintsPage /></ProtectedLayout>} />
            <Route path="/analyzer" element={<ProtectedLayout><AiAnalyzerPage /></ProtectedLayout>} />
            <Route path="/root-causes" element={<ProtectedLayout><RootCausePage /></ProtectedLayout>} />
            <Route path="/districts" element={<ProtectedLayout><DistrictAnalyticsPage /></ProtectedLayout>} />
            <Route path="/predictive" element={<ProtectedLayout><PredictiveAnalyticsPage /></ProtectedLayout>} />
            <Route path="/recommendations" element={<ProtectedLayout><RecommendationsPage /></ProtectedLayout>} />
            <Route path="/interventions" element={<ProtectedLayout><InterventionsPage /></ProtectedLayout>} />
            <Route path="/reports-settings" element={<ProtectedLayout><ReportsSettingsPage /></ProtectedLayout>} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </Suspense>
      </AuthProvider>
    </ErrorBoundary>
  );
}
