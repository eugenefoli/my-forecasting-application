"use client";

import { Suspense, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { runForecast } from "@/services/api";

function ForecastConfigInner() {
  const router = useRouter();
  const params = useSearchParams();

  const [uploadId, setUploadId] = useState(params.get("upload_id") ?? "");
  const [dateCol, setDateCol] = useState(params.get("date_col") ?? "date");
  const [valueCols, setValueCols] = useState(params.get("value_cols") ?? "");
  const [horizon, setHorizon] = useState(12);
  const [strategy, setStrategy] = useState<"expanding" | "walk_forward">("expanding");
  const [nWindows, setNWindows] = useState(3);
  const [phase, setPhase] = useState<"mvp" | "full">("full");
  const [impute, setImpute] = useState<"linear" | "ffill" | "zero">("linear");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!uploadId) { setError("Please upload a dataset first."); return; }
    setSubmitting(true);
    setError(null);
    try {
      const res = await runForecast({
        job_id: uploadId,
        date_col: dateCol,
        value_cols: valueCols.split(",").map((s) => s.trim()).filter(Boolean),
        horizon,
        strategy,
        n_windows: nWindows,
        phase,
        impute_strategy: impute,
      });
      router.push(`/results/${res.job_id}`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to start forecast");
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-2xl space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">New Forecast</h1>
        <p className="text-gray-500 mt-1 text-sm">Configure and run your forecasting job</p>
      </div>

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 rounded-lg px-4 py-3 text-sm">{error}</div>
      )}

      <form onSubmit={handleSubmit} className="bg-white rounded-xl border border-gray-200 shadow-sm p-6 space-y-5">
        {/* Upload ID */}
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Upload ID</label>
          <input
            type="text"
            value={uploadId}
            onChange={(e) => setUploadId(e.target.value)}
            placeholder="Paste the upload_id from the Data page"
            className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400"
          />
        </div>

        {/* Column config */}
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Date Column</label>
            <input
              type="text"
              value={dateCol}
              onChange={(e) => setDateCol(e.target.value)}
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Value Columns (comma-separated)</label>
            <input
              type="text"
              value={valueCols}
              onChange={(e) => setValueCols(e.target.value)}
              placeholder="e.g. sales, units, revenue"
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400"
            />
          </div>
        </div>

        {/* Horizon */}
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Forecast Horizon — <span className="font-bold text-indigo-600">{horizon}</span> periods
          </label>
          <input
            type="range"
            min={1}
            max={120}
            value={horizon}
            onChange={(e) => setHorizon(Number(e.target.value))}
            className="w-full accent-indigo-600"
          />
          <div className="flex justify-between text-xs text-gray-400 mt-1"><span>1</span><span>120</span></div>
        </div>

        {/* Validation strategy */}
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Validation Strategy</label>
            <select
              value={strategy}
              onChange={(e) => setStrategy(e.target.value as "expanding" | "walk_forward")}
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400"
            >
              <option value="expanding">Expanding Window CV</option>
              <option value="walk_forward">Walk-Forward Backtesting</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              CV Windows — <span className="font-bold text-indigo-600">{nWindows}</span>
            </label>
            <input
              type="range"
              min={1}
              max={10}
              value={nWindows}
              onChange={(e) => setNWindows(Number(e.target.value))}
              className="w-full accent-indigo-600"
            />
          </div>
        </div>

        {/* Phase + imputation */}
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Models</label>
            <select
              value={phase}
              onChange={(e) => setPhase(e.target.value as "mvp" | "full")}
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400"
            >
              <option value="full">All 5 Models (Recommended)</option>
              <option value="mvp">Baseline + ARIMA only</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Imputation</label>
            <select
              value={impute}
              onChange={(e) => setImpute(e.target.value as "linear" | "ffill" | "zero")}
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400"
            >
              <option value="linear">Linear Interpolation</option>
              <option value="ffill">Forward Fill</option>
              <option value="zero">Fill with Zero</option>
            </select>
          </div>
        </div>

        <button
          type="submit"
          disabled={submitting}
          className="w-full bg-indigo-600 hover:bg-indigo-700 disabled:bg-indigo-300 text-white py-3 rounded-lg font-medium transition-colors"
        >
          {submitting ? "Submitting…" : "🚀 Run Forecast"}
        </button>
      </form>
    </div>
  );
}

export default function ForecastPage() {
  return (
    <Suspense>
      <ForecastConfigInner />
    </Suspense>
  );
}
