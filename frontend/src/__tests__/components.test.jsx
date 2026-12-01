import React from "react";
import { describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";
import { MemoryRouter } from "react-router-dom";

import StatCard from "../components/StatCard";
import StatusBadge from "../components/StatusBadge";
import AiDisclaimerBanner from "../components/AiDisclaimerBanner";
import Layout from "../components/Layout";
import ErrorBoundary from "../components/ErrorBoundary";
import LoginPage from "../pages/LoginPage";
import { AuthProvider } from "../context/AuthContext";
import { api } from "../api/client";

vi.spyOn(api, "demoAccounts").mockResolvedValue({
  accounts: [
    {
      username: "state.nodal",
      role: "state_admin",
      label: "State Nodal Officer (Admin)",
      scope: "All MP Districts • Full Access",
      demo_pass: "MpGov@2026",
    },
  ],
});

describe("Core UI Components", () => {
  it("renders StatCard with title, value, subtitle, and badge", () => {
    render(
      <StatCard
        title="Total Complaints"
        value={230}
        subtitle="Across 16 MP districts"
        badge="Live"
      />
    );
    expect(screen.getByText("Total Complaints")).toBeInTheDocument();
    expect(screen.getByText("230")).toBeInTheDocument();
    expect(screen.getByText("Across 16 MP districts")).toBeInTheDocument();
    expect(screen.getByText("Live")).toBeInTheDocument();
  });

  it("renders StatusBadge for grievance and verification statuses", () => {
    const { rerender } = render(<StatusBadge value="Resolved" />);
    expect(screen.getByText("Resolved")).toHaveClass("text-emerald-700");

    rerender(<StatusBadge value="Critical" />);
    expect(screen.getByText("Critical")).toHaveClass("bg-rose-600");
  });

  it("renders AiDisclaimerBanner with explicit AI decision-support notice", () => {
    render(<AiDisclaimerBanner />);
    expect(screen.getByText(/AI-Generated Analytical Output/i)).toBeInTheDocument();
    expect(screen.getByText(/never trigger automated penalties/i)).toBeInTheDocument();
  });

  it("renders accessible LoginPage form labels, demo accounts, and submit button", async () => {
    render(
      <MemoryRouter>
        <AuthProvider>
          <LoginPage />
        </AuthProvider>
      </MemoryRouter>
    );
    expect(screen.getByLabelText(/Officer Username/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Password/i)).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: /Sign In to Command Platform/i })
    ).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.getByText("State Nodal Officer (Admin)")).toBeInTheDocument();
    });
  });

  it("renders Layout with skip link, primary navigation landmark, and main content", () => {
    render(
      <MemoryRouter>
        <AuthProvider>
          <Layout>
            <div>Dashboard Body</div>
          </Layout>
        </AuthProvider>
      </MemoryRouter>
    );
    expect(screen.getByText("Skip to main content")).toBeInTheDocument();
    expect(screen.getByRole("navigation", { name: /Primary navigation/i })).toBeInTheDocument();
    expect(screen.getByRole("main")).toBeInTheDocument();
  });

  it("catches render errors in ErrorBoundary and renders an accessible alert", () => {
    const consoleSpy = vi.spyOn(console, "error").mockImplementation(() => {});
    function Bomb() {
      throw new Error("Simulated widget crash");
    }
    render(
      <ErrorBoundary>
        <Bomb />
      </ErrorBoundary>
    );
    expect(screen.getByRole("alert")).toBeInTheDocument();
    expect(screen.getByText("Something went wrong")).toBeInTheDocument();
    expect(screen.getByText("Simulated widget crash")).toBeInTheDocument();
    consoleSpy.mockRestore();
  });
});
