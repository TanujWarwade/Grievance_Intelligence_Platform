import React, { useEffect, useState } from "react";
import {
  AlertCircle,
  BrainCircuit,
  CheckCircle2,
  Languages,
  SearchCheck,
  ShieldCheck,
  Sparkles,
  Tag,
} from "lucide-react";
import { api } from "../api/client";
import AiDisclaimerBanner from "../components/AiDisclaimerBanner";
import StatusBadge from "../components/StatusBadge";

const PRESET_SAMPLES = [
  {
    label: "Hindi: Water Contamination",
    district: "Bhopal",
    text: "पिछले पांच दिनों से नल में गंदा और बदबूदार पानी आ रहा है। पाइपलाइन में नाली का पानी मिल रहा है, तुरंत जांच करें।",
  },
  {
    label: "English: Transformer Failure",
    district: "Indore",
    text: "The 100 kVA distribution transformer has burnt out twice this month due to overload. Entire colony has no electricity for 20 hours.",
  },
  {
    label: "Hinglish: PDS Biometric + PII Test",
    district: "Ratlam",
    text: "Rashan dukan par biometric PoS machine baar-baar fail ho rahi hai aur gehu kam mil raha hai. Call 9876543210 for details.",
  },
  {
    label: "Hindi: Road & Drainage",
    district: "Jabalpur",
    text: "मुख्य सड़क पर बड़े गड्ढे हो गए हैं और नाली जाम होने से जलभराव हो रहा है। दोपहिया वाहन फिसल रहे हैं।",
  },
];

export default function AiAnalyzerPage() {
  const [text, setText] = useState(PRESET_SAMPLES[0].text);
  const [district, setDistrict] = useState(PRESET_SAMPLES[0].district);
  const [threshold, setThreshold] = useState(0.45);
  const [districts, setDistricts] = useState([]);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .getComplaintsMeta()
      .then((m) => setDistricts(m.districts || []))
      .catch(() => {});
  }, []);

  const handleAnalyze = async (e) => {
    if (e) e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const res = await api.analyzeText({
        text,
        district: district || undefined,
        similarity_threshold: Number(threshold),
      });
      setResult(res);
    } catch (err) {
      setError(err.message || "AI analysis failed");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    handleAnalyze();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const langLabel = {
    hi: "Hindi (Devanagari)",
    en: "English",
    mixed: "Bilingual / Hinglish",
  };

  return (
    <div className="space-y-6">
      <AiDisclaimerBanner
        title="Bilingual AI Complaint Analyzer (Hindi + English + Hinglish)"
        message="Uses Scikit-learn TF-IDF classification, bilingual concept expansion, sentiment scoring, and cosine similarity matching. Outputs are model-assisted suggestions and should be confirmed by an officer."
      />

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        {/* Input Console */}
        <div className="xl:col-span-5 bg-white rounded-xl border border-slate-200 shadow-card p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-bold text-navy-900 flex items-center gap-2">
              <BrainCircuit className="w-5 h-5 text-navy-700" />
              Grievance Text Input
            </h3>
            <span className="text-[11px] font-semibold px-2 py-0.5 rounded bg-emerald-50 text-emerald-700 border border-emerald-200">
              PII Auto-Scrubbing Active
            </span>
          </div>

          <div className="flex flex-wrap gap-1.5">
            {PRESET_SAMPLES.map((sample) => (
              <button
                key={sample.label}
                type="button"
                onClick={() => {
                  setText(sample.text);
                  setDistrict(sample.district);
                }}
                className="text-[11px] font-medium px-2.5 py-1 rounded-lg border border-slate-200 bg-slate-50 hover:bg-navy-900 hover:text-white transition-colors"
              >
                {sample.label}
              </button>
            ))}
          </div>

          <form onSubmit={handleAnalyze} className="space-y-4">
            <div>
              <label htmlFor="analyzer-text" className="block text-xs font-semibold text-slate-600 mb-1.5">
                Complaint Text (Hindi Devanagari, English, or Hinglish)
              </label>
              <textarea
                id="analyzer-text"
                rows={6}
                required
                minLength={6}
                value={text}
                onChange={(e) => setText(e.target.value)}
                placeholder="Paste citizen grievance text in Hindi or English..."
                className="w-full rounded-xl border border-slate-300 p-3 text-sm focus:outline-none focus:ring-2 focus:ring-navy-700"
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label htmlFor="analyzer-district" className="block text-xs font-semibold text-slate-600 mb-1">
                  District Context (Optional)
                </label>
                <select
                  id="analyzer-district"
                  value={district}
                  onChange={(e) => setDistrict(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                >
                  <option value="">Any District</option>
                  {districts.map((d) => (
                    <option key={d} value={d}>{d}</option>
                  ))}
                </select>
              </div>
              <div>
                <label htmlFor="analyzer-threshold" className="block text-xs font-semibold text-slate-600 mb-1">
                  Duplicate Threshold: <span className="font-mono">{Math.round(threshold * 100)}%</span>
                </label>
                <input
                  id="analyzer-threshold"
                  type="range"
                  min="0.25"
                  max="0.85"
                  step="0.05"
                  value={threshold}
                  onChange={(e) => setThreshold(parseFloat(e.target.value))}
                  className="w-full mt-2 accent-navy-900"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-xl bg-navy-900 hover:bg-navy-800 text-white font-semibold py-2.5 text-sm flex items-center justify-center gap-2 transition-colors disabled:opacity-60"
            >
              <Sparkles className="w-4 h-4 text-amber-400" />
              {loading ? "Analyzing Grievance..." : "Run AI Classification & Duplicate Check"}
            </button>
          </form>

          {error && (
            <div className="rounded-lg bg-rose-50 border border-rose-200 p-3 text-xs text-rose-700">
              {error}
            </div>
          )}
        </div>

        {/* Output Intelligence Panel */}
        <div className="xl:col-span-7 space-y-5">
          {result && (
            <>
              {/* Top Prediction Cards */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="bg-white rounded-xl border border-slate-200 shadow-card p-5">
                  <div className="flex items-center justify-between text-xs text-slate-500">
                    <span className="font-semibold uppercase tracking-wider">Predicted Department</span>
                    <span className="font-mono font-bold text-indigo-700">
                      {Math.round(result.department_confidence * 100)}% Conf.
                    </span>
                  </div>
                  <p className="mt-2 text-base font-bold text-navy-900">{result.predicted_department}</p>
                  <p className="mt-1 text-xs text-slate-600">
                    Category: <b className="text-slate-800">{result.predicted_category}</b>
                  </p>
                  <div className="mt-3 h-2 rounded-full bg-slate-100 overflow-hidden">
                    <div
                      className="h-full bg-navy-800 rounded-full transition-all"
                      style={{ width: `${Math.round(result.department_confidence * 100)}%` }}
                    />
                  </div>
                </div>

                <div className="bg-white rounded-xl border border-slate-200 shadow-card p-5 space-y-2.5">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                      NLP Signals & Triage
                    </span>
                    <StatusBadge value={result.suggested_priority} />
                  </div>
                  <div className="flex items-center gap-2 text-xs text-slate-700">
                    <Languages className="w-4 h-4 text-navy-700" />
                    <span>
                      Detected Language: <b>{langLabel[result.detected_language] || result.detected_language}</b>
                    </span>
                  </div>
                  <div className="flex items-center gap-2 text-xs text-slate-700">
                    <AlertCircle className="w-4 h-4 text-rose-600" />
                    <span>
                      Sentiment: <b>{result.sentiment_label}</b> (score {result.sentiment_score})
                    </span>
                  </div>
                  <div className="flex items-center gap-2 text-xs text-slate-700">
                    <ShieldCheck className="w-4 h-4 text-emerald-600" />
                    <span>
                      PII Scrubbed: <b>{result.pii_redacted ? "Yes (Masked)" : "No PII detected"}</b>
                    </span>
                  </div>
                </div>
              </div>

              {/* Sanitized Text & Keywords */}
              <div className="bg-white rounded-xl border border-slate-200 shadow-card p-5 space-y-3">
                <div className="flex items-center justify-between">
                  <h4 className="text-sm font-bold text-navy-900 flex items-center gap-1.5">
                    <Tag className="w-4 h-4 text-navy-700" />
                    Extracted Keywords & Sanitized Text
                  </h4>
                  <span className="text-[11px] text-indigo-700 font-medium">{result.ai_label}</span>
                </div>
                <p className="text-xs bg-slate-50 border border-slate-200 rounded-lg p-3 text-slate-700">
                  {result.scrubbed_text}
                </p>
                <div className="flex flex-wrap gap-2">
                  {(result.keywords || []).map((kw) => (
                    <span
                      key={kw}
                      className="px-2.5 py-1 rounded-lg text-xs font-semibold bg-indigo-50 text-indigo-800 border border-indigo-200"
                    >
                      {kw}
                    </span>
                  ))}
                </div>
              </div>

              {/* Duplicate & Similarity Matching */}
              <div className="bg-white rounded-xl border border-slate-200 shadow-card p-5 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h4 className="text-sm font-bold text-navy-900 flex items-center gap-2">
                    <SearchCheck className="w-4 h-4 text-navy-700" />
                    Duplicate & Similarity Matching
                  </h4>
                  {result.is_potential_duplicate ? (
                    <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-bold bg-rose-50 text-rose-700 border border-rose-200">
                      Potential Repeat / Duplicate Detected (≥ {Math.round(result.duplicate_threshold_used * 100)}%)
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-bold bg-emerald-50 text-emerald-700 border border-emerald-200">
                      <CheckCircle2 className="w-3.5 h-3.5" /> No Exact Duplicate Above Threshold
                    </span>
                  )}
                </div>

                {(result.similar_complaints || []).length === 0 ? (
                  <p className="text-xs text-slate-500 py-4 text-center">
                    No matching historical grievances above baseline similarity.
                  </p>
                ) : (
                  <div className="divide-y divide-slate-100">
                    {result.similar_complaints.map((m) => (
                      <div key={m.complaint_code} className="py-2.5 flex items-center justify-between gap-4">
                        <div className="min-w-0">
                          <div className="flex items-center gap-2">
                            <span className="font-mono text-xs font-bold text-navy-900">
                              {m.complaint_code}
                            </span>
                            <span className="text-xs font-semibold text-slate-600">{m.district}</span>
                            <StatusBadge value={m.status} />
                          </div>
                          <p className="text-xs font-medium text-slate-800 mt-1 truncate">{m.title}</p>
                          <p className="text-[11px] text-slate-500 truncate">{m.department} • {m.category}</p>
                        </div>
                        <div className="text-right shrink-0">
                          <span
                            className={`font-mono text-sm font-bold ${
                              m.similarity >= result.duplicate_threshold_used
                                ? "text-rose-600"
                                : "text-navy-700"
                            }`}
                          >
                            {Math.round(m.similarity * 100)}%
                          </span>
                          <p className="text-[10px] text-slate-600">Cosine Sim.</p>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
