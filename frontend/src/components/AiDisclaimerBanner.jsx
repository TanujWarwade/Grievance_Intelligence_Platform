import React from "react";
import { ShieldAlert, Sparkles } from "lucide-react";

export default function AiDisclaimerBanner({
  title = "AI-Generated Analytical Output — Officer Verification Required",
  message = "Model hypotheses, similarity matches, and forecasts are decision-support estimates based on historical synthetic grievances. They do not represent verified facts and never trigger automated penalties against citizens or officers.",
  variant = "indigo",
}) {
  const styles =
    variant === "amber"
      ? "bg-amber-50/90 border-amber-200 text-amber-950"
      : "bg-indigo-50/85 border-indigo-200 text-navy-900";

  const iconBg = variant === "amber" ? "bg-amber-100 text-amber-700" : "bg-indigo-100 text-indigo-700";

  return (
    <div className={`rounded-xl border px-4 py-3 flex items-start gap-3 ${styles}`}>
      <div className={`w-8 h-8 rounded-lg flex items-center justify-center shrink-0 mt-0.5 ${iconBg}`}>
        {variant === "amber" ? <ShieldAlert className="w-4 h-4" /> : <Sparkles className="w-4 h-4" />}
      </div>
      <div className="text-xs leading-relaxed">
        <p className="font-semibold text-sm">{title}</p>
        <p className="mt-0.5 opacity-90">{message}</p>
      </div>
    </div>
  );
}
