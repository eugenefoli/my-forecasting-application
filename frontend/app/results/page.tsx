"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { listJobs, type JobSummary } from "@/services/api";

function StatusBadge({ status }: { status: string }) {
  const colors: Record<string, string> = {
    done: "bg-green-100 text-green-700",
    running: "bg-blue-100 text-blue-700 animate-pulse",
    pending: "bg-yellow-100 text-yellow-700 animate-pulse",
    failed: "bg-red-100 text-red-700",
  };
  return (
    <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${colors[status] ?? "bg-gray-100 text-gray-600"}`}>
      {status}
    </span>
  );
}

export default function ResultsListPage() {
  const [jobs, setJobs] = useState<JobSummary[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    listJobs().then(setJobs).finally(() => setLoading(false));
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Results</h1>
          <p className="text-gray-500 mt-1 text-sm">All forecast jobs</p>
        </div>
        <Link
          href="/forecast"
          className="bg-indigo-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-indigo-700"
        >
          + New Forecast
        </Link>
      </div>

      <div className="bg-white rounded-xl border border-gray-200 shadow-sm overflow-hidden">
        {loading ? (
          <div className="p-8 text-center text-gray-400 animate-pulse">Loading…</div>
        ) : jobs.length === 0 ? (
          <div className="p-8 text-center text-gray-400">No jobs yet.</div>
        ) : (
          <table className="w-full text-sm">
            <thead className="bg-gray-50 text-xs text-gray-500 uppercase">
              <tr>
                <th className="px-6 py-3 text-left font-medium">Dataset</th>
                <th className="px-6 py-3 text-left font-medium">Status</th>
                <th className="px-6 py-3 text-left font-medium">Created</th>
                <th className="px-6 py-3 text-left font-medium"></th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {jobs.map((j) => (
                <tr key={j.id} className="hover:bg-gray-50">
                  <td className="px-6 py-3 font-medium text-gray-800">{j.dataset_name ?? "—"}</td>
                  <td className="px-6 py-3"><StatusBadge status={j.status} /></td>
                  <td className="px-6 py-3 text-gray-500">{new Date(j.created_at).toLocaleString()}</td>
                  <td className="px-6 py-3">
                    <Link href={`/results/${j.id}`} className="text-indigo-600 hover:underline text-xs">
                      View Results →
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
