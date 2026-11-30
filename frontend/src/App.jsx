import React from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext";
import Layout from "./components/Layout";
import LoginPage from "./pages/LoginPage";
import DashboardPage from "./pages/DashboardPage";
import ComplaintsPage from "./pages/ComplaintsPage";
import AiAnalyzerPage from "./pages/AiAnalyzerPage";
import RootCausePage from "./pages/RootCausePage";
import DistrictAnalyticsPage from "./pages/DistrictAnalyticsPage";
import PredictiveAnalyticsPage from "./pages/PredictiveAnalyticsPage";
import RecommendationsPage from "./pages/RecommendationsPage";
import InterventionsPage from "./pages/InterventionsPage";
import ReportsSettingsPage from "./pages/ReportsSettingsPage";

function ProtectedLayout({ children }) {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#F4F6FA] text-navy-900 font-semibold text-sm">
        Initializing MP Grievance Intelligence Platform...
      </div>
    );
  }
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  return <Layout>{children}</Layout>;
}

export default function App() {
  return (
    <AuthProvider>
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
    </AuthProvider>
  );
}
