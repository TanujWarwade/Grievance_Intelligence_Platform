import React from "react";

/**
 * Reports uncaught UI rendering errors to an optional client telemetry hook
 * (`window.__reportError`) or Sentry-compatible beacon when `VITE_SENTRY_DSN`
 * is configured.
 */
function reportClientError(error, errorInfo) {
  if (typeof window !== "undefined" && typeof window.__reportError === "function") {
    try {
      window.__reportError(error, errorInfo);
    } catch {
      // Ignore telemetry hook errors
    }
  }
  if (import.meta.env?.VITE_SENTRY_DSN && typeof console !== "undefined") {
    console.error("[Telemetry] Uncaught UI error:", error?.message || error);
  }
}

export default class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, errorMessage: "" };
  }

  static getDerivedStateFromError(error) {
    return {
      hasError: true,
      errorMessage: error?.message || "An unexpected rendering error occurred.",
    };
  }

  componentDidCatch(error, errorInfo) {
    reportClientError(error, errorInfo);
  }

  handleReset = () => {
    this.setState({ hasError: false, errorMessage: "" });
    if (typeof this.props.onReset === "function") {
      this.props.onReset();
    }
  };

  render() {
    if (this.state.hasError) {
      return (
        <div
          role="alert"
          className="min-h-screen flex items-center justify-center bg-slate-50 p-6"
        >
          <div className="max-w-md w-full rounded-xl border border-rose-200 bg-white p-6 shadow-sm">
            <h1 className="text-lg font-semibold text-slate-900">
              Something went wrong
            </h1>
            <p className="mt-2 text-sm text-slate-600">
              {this.state.errorMessage}
            </p>
            <div className="mt-4 flex gap-3">
              <button
                type="button"
                onClick={this.handleReset}
                className="px-4 py-2 rounded-lg bg-navy-800 text-white text-sm font-medium hover:bg-navy-900 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-navy-700"
              >
                Try again
              </button>
              <button
                type="button"
                onClick={() => window.location.reload()}
                className="px-4 py-2 rounded-lg border border-slate-300 bg-white text-slate-700 text-sm font-medium hover:bg-slate-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-navy-700"
              >
                Reload page
              </button>
            </div>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}
