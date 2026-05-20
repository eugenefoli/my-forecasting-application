"use client";

import { useMemo, useState } from "react";
import type { SeriesResult } from "@/services/api";

type SortKey = "mape" | "mae" | "rmse";

interface Props {
  cvResults: SeriesResult["cv_results"];
}

export function ModelCompareTable({ cvResults }: Props) {
  const [sortKey, setSortKey] = useState<SortKey>("mape");

  const rows = useMemo(() => {
    if (!cvResults) return [];
    return [...cvResults]
      .filter((r) => r.cv_metrics !== null)
      .sort((a, b) => (a.cv_metrics![sortKey] ?? Infinity) - (b.cv_metrics![sortKey] ?? Infinity));
  }, [cvResults, sortKey]);

  if (!rows.length) return null;

  const best = rows[0]?.name;

  const Header = ({ label, k }: { label: string; k: SortKey }) => (
    <th
      className={`px-4 py-3 text-left text-xs font-medium uppercase cursor-pointer select-none
        ${sortKey === k ? "text-indigo-600" : "text-gray-500 hover:text-gray-700"}`}
      onClick={() => setSortKey(k)}
    >
      {label} {sortKey === k ? "▲" : ""}
    </th>
  );

  return (
    <div className="bg-white rounded-xl border border-gray-200 shadow-sm overflow-hidden">
      <div className="px-4 py-3 border-b border-gray-100">
        <h3 className="font-semibold text-gray-800 text-sm">Model Comparison (click header to sort)</h3>
      </div>
      <table className="w-full text-sm">
        <thead className="bg-gray-50">
          <tr>
            <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Model</th>
            <Header label="MAPE %" k="mape" />
            <Header label="MAE" k="mae" />
            <Header label="RMSE" k="rmse" />
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-100">
          {rows.map((r) => (
            <tr key={r.name} className={r.name === best ? "bg-green-50" : "hover:bg-gray-50"}>
              <td className="px-4 py-3 font-medium text-gray-800 flex items-center gap-2">
                {r.name === best && <span className="text-green-600 text-xs">★ Best</span>}
                {r.name}
              </td>
              <td className="px-4 py-3 text-gray-700">{r.cv_metrics!.mape.toFixed(2)}%</td>
              <td className="px-4 py-3 text-gray-700">{r.cv_metrics!.mae.toFixed(2)}</td>
              <td className="px-4 py-3 text-gray-700">{r.cv_metrics!.rmse.toFixed(2)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
