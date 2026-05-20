"use client";

import { use } from "react";
import Link from "next/link";
import { useForecastJob } from "@/hooks/useForecastJob";
import { ForecastChart } from "@/components/charts/ForecastChart";
import { ModelCompareTable } from "@/components/charts/ModelCompareTable";
import { getExportUrl, type SeriesResult } from "@/services/api";

function Spinner() {
  return (
    <div className="flex flex-col items-center justify-center py-24 gap-4">
      <div className="w-10 h-10 rounded-full border-4 border-indigo-200 border-t-indigo-600 animate-spin" />
      <p className="text-gray-500 text-sm">Running models in parallel…</p>
    </div>
  );
}

function SeriesCard({ result }: { result: SeriesResult }) {
  const best = result.best_model;
  const forecasts = best ? result.final_forecasts?.[best] : null;
  const h = forecasts?.forecast.length ?? 0;

  const chartForecasts = forecasts
    ? forecasts.forecast.map((v, i) => ({
        ds: `+${i + 1}`,
        forecast: v,
        lower: forecasts.lower?.[i],
        upper: forecasts.upper?.[i],
      }))
    : [];

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-3">
        <h3 className="font-semibold text-gray-800">{result.series_id}</h3>
        {best && (
          <span className="bg-green-100 text-green-700 text-xs px-2 py-0.5 rounded-full font-medium">
            Best: {best}
          </span>
        )}
        {result.status === "failed" && (
          <span className="bg-red-100 text-red-700 text-xs px-2 py-0.5 rounded-full font-medium">
            Failed: {result.error}
          </span>
        )}
      </div>

      {chartForecasts.length > 0 && (
        <ForecastChart
          actuals={[]}
          forecasts={chartForecasts}
          title={`${result.series_id} — ${h}-period forecast (${best})`}
        />
      )}

      {result.cv_results && (
        <ModelCompareTable cvResults={result.cv_results} />
      )}
    </div>
  );
}

export default function JobDetailPage({ params }: { params: Promise<{ jobId: string }> }) {
  const { jobId } = use(params);
  const { job, error, isPolling } = useForecastJob(jobId);

  if (error) {
    return (
      <div className="bg-red-50 border border-red-200 text-red-700 rounded-lg p-6">
        <p className="font-medium">Error loading job</p>
        <p className="text-sm mt-1">{error}</p>
      </div>
    );
  }

  if (!job || isPolling) {
    return <Spinner />;
  }

  if (job.status === "failed") {
    return (
      <div className="space-y-4">
        <h1 className="text-2xl font-bold text-gray-900">Forecast Failed</h1>
        <div className="bg-red-50 border border-red-200 text-red-700 rounded-lg p-4 text-sm">
          {job.error ?? "Unknown error"}
        </div>
      </div>
    );
  }

  const seriesResults: SeriesResult[] = job.result ?? [];

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <div className="text-xs text-gray-400 mb-1">
            <Link href="/results" className="hover:underline">Results</Link> / {jobId.slice(0, 8)}…
          </div>
          <h1 className="text-2xl font-bold text-gray-900">{job.dataset_name ?? "Forecast Job"}</h1>
          <p className="text-sm text-gray-400 mt-1">
            {seriesResults.length} series · {new Date(job.created_at).toLocaleString()}
          </p>
        </div>
        <a
          href={getExportUrl(jobId)}
          download
          className="bg-white border border-gray-300 text-gray-700 px-4 py-2 rounded-lg text-sm font-medium hover:bg-gray-50 transition-colors flex items-center gap-2"
        >
          ↓ Export CSV
        </a>
      </div>

      {/* Summary bar */}
      {seriesResults.length > 0 && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          {[
            { label: "Series", value: seriesResults.length },
            { label: "Successful", value: seriesResults.filter((r) => r.status === "success").length },
            { label: "Failed", value: seriesResults.filter((r) => r.status === "failed").length },
            {
              label: "Top Model",
              value: (() => {
                const counts: Record<string, number> = {};
                seriesResults.forEach((r) => { if (r.best_model) counts[r.best_model] = (counts[r.best_model] ?? 0) + 1; });
                return Object.entries(counts).sort((a, b) => b[1] - a[1])[0]?.[0] ?? "—";
              })(),
            },
          ].map(({ label, value }) => (
            <div key={label} className="bg-white rounded-xl border border-gray-200 shadow-sm p-4">
              <div className="text-xs text-gray-500 mb-1">{label}</div>
              <div className="text-xl font-bold text-gray-900">{value}</div>
            </div>
          ))}
        </div>
      )}

      {/* Series cards */}
      {seriesResults.map((r) => (
        <SeriesCard key={r.series_id} result={r} />
      ))}

      {seriesResults.length === 0 && (
        <div className="text-center text-gray-400 py-12">No series results available.</div>
      )}
    </div>
  );
}
