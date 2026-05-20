"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { uploadFile, getQualityReport, type UploadResponse, type QualityReport } from "@/services/api";

function QualityBadge({ value, label, warn }: { value: number | string; label: string; warn?: boolean }) {
  return (
    <div className={`rounded-lg border p-4 ${warn ? "border-amber-300 bg-amber-50" : "border-gray-200 bg-white"}`}>
      <div className="text-xs text-gray-500 mb-1">{label}</div>
      <div className={`text-xl font-bold ${warn ? "text-amber-700" : "text-gray-900"}`}>{value}</div>
    </div>
  );
}

export default function DataPage() {
  const router = useRouter();
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [upload, setUpload] = useState<UploadResponse | null>(null);
  const [quality, setQuality] = useState<QualityReport | null>(null);
  const [dateCol, setDateCol] = useState("");
  const [valueCol, setValueCol] = useState("");
  const [error, setError] = useState<string | null>(null);

  const handleFile = async (file: File) => {
    setError(null);
    setUploading(true);
    try {
      const result = await uploadFile(file);
      setUpload(result);
      // Auto-detect date column
      const autoDate = result.columns.find(
        (c) => result.dtypes[c]?.includes("object") || c.toLowerCase().includes("date") || c.toLowerCase().includes("time")
      ) ?? result.columns[0];
      setDateCol(autoDate);
      setValueCol(result.columns.find((c) => c !== autoDate) ?? result.columns[1] ?? "");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Upload failed");
    } finally {
      setUploading(false);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragging(false);
    const file = e.dataTransfer.files[0];
    if (file) handleFile(file);
  };

  const handleQualityCheck = async () => {
    if (!upload || !dateCol || !valueCol) return;
    try {
      const report = await getQualityReport(upload.upload_id, dateCol, valueCol);
      setQuality(report);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Quality check failed");
    }
  };

  const handleProceed = () => {
    if (!upload) return;
    router.push(`/forecast?upload_id=${upload.upload_id}&date_col=${dateCol}&value_cols=${valueCol}`);
  };

  return (
    <div className="space-y-8 max-w-3xl">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Data</h1>
        <p className="text-gray-500 mt-1 text-sm">Upload a CSV / Excel file to begin forecasting</p>
      </div>

      {/* Drop zone */}
      {!upload && (
        <div
          className={`border-2 border-dashed rounded-xl p-12 text-center transition-colors cursor-pointer
            ${dragging ? "border-indigo-400 bg-indigo-50" : "border-gray-300 hover:border-indigo-300 hover:bg-gray-50"}`}
          onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
          onDragLeave={() => setDragging(false)}
          onDrop={handleDrop}
          onClick={() => document.getElementById("file-input")?.click()}
        >
          <input
            id="file-input"
            type="file"
            accept=".csv,.xlsx,.xls"
            className="hidden"
            onChange={(e) => e.target.files?.[0] && handleFile(e.target.files[0])}
          />
          <div className="text-4xl mb-3">📂</div>
          {uploading ? (
            <p className="text-indigo-600 font-medium animate-pulse">Uploading…</p>
          ) : (
            <>
              <p className="font-medium text-gray-700">Drag & drop your CSV or Excel file here</p>
              <p className="text-sm text-gray-400 mt-1">or click to browse</p>
            </>
          )}
        </div>
      )}

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 rounded-lg px-4 py-3 text-sm">{error}</div>
      )}

      {/* Column config */}
      {upload && (
        <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-gray-800">
              ✅ {upload.filename} — {upload.rows.toLocaleString()} rows
            </h2>
            <button
              onClick={() => { setUpload(null); setQuality(null); setError(null); }}
              className="text-xs text-gray-400 hover:text-red-500"
            >
              Remove
            </button>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Date / Time Column</label>
              <select
                value={dateCol}
                onChange={(e) => setDateCol(e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400"
              >
                {upload.columns.map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Value Column (target)</label>
              <select
                value={valueCol}
                onChange={(e) => setValueCol(e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400"
              >
                {upload.columns.filter((c) => c !== dateCol).map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
          </div>

          <div className="flex gap-3">
            <button
              onClick={handleQualityCheck}
              className="bg-gray-100 hover:bg-gray-200 text-gray-700 px-4 py-2 rounded-lg text-sm font-medium transition-colors"
            >
              Check Data Quality
            </button>
            <button
              onClick={handleProceed}
              className="bg-indigo-600 hover:bg-indigo-700 text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors"
            >
              Proceed to Forecast →
            </button>
          </div>

          {/* Preview table */}
          <div className="overflow-x-auto rounded-lg border border-gray-100">
            <table className="w-full text-xs">
              <thead className="bg-gray-50 text-gray-500">
                <tr>
                  {upload.columns.map((c) => (
                    <th key={c} className="px-3 py-2 text-left font-medium">{c}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-50">
                {upload.preview.map((row, i) => (
                  <tr key={i}>
                    {upload.columns.map((c) => (
                      <td key={c} className="px-3 py-2 text-gray-700">{String(row[c] ?? "")}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Quality report */}
      {quality && (
        <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-6 space-y-4">
          <h2 className="font-semibold text-gray-800">Data Quality Report</h2>
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-4">
            <QualityBadge label="Observations" value={quality.n_observations} />
            <QualityBadge label="Missing %" value={`${quality.missing_pct}%`} warn={quality.missing_pct > 5} />
            <QualityBadge label="Duplicates" value={quality.n_duplicates} warn={quality.n_duplicates > 0} />
            <QualityBadge label="Gaps" value={quality.n_gaps} warn={quality.n_gaps > 0} />
            <QualityBadge label="Outliers" value={quality.n_outliers} warn={quality.n_outliers > 0} />
            <QualityBadge label="Frequency" value={quality.frequency_name} />
          </div>
        </div>
      )}
    </div>
  );
}
