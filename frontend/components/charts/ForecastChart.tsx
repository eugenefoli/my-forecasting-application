"use client";

import {
  ResponsiveContainer,
  ComposedChart,
  Line,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from "recharts";

interface ForecastChartProps {
  actuals: { ds: string; value: number }[];
  forecasts: { ds: string; forecast: number; lower?: number; upper?: number }[];
  title?: string;
}

export function ForecastChart({ actuals, forecasts, title }: ForecastChartProps) {
  const data = [
    ...actuals.map((p) => ({ ds: p.ds, actual: p.value })),
    ...forecasts.map((p) => ({
      ds: p.ds,
      forecast: p.forecast,
      ci: p.lower !== undefined && p.upper !== undefined
        ? [p.lower, p.upper] as [number, number]
        : undefined,
    })),
  ];

  return (
    <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-6">
      {title && <h3 className="font-semibold text-gray-800 mb-4">{title}</h3>}
      <ResponsiveContainer width="100%" height={320}>
        <ComposedChart data={data} margin={{ top: 5, right: 20, bottom: 5, left: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
          <XAxis
            dataKey="ds"
            tick={{ fontSize: 11, fill: "#6b7280" }}
            tickFormatter={(v) => String(v).slice(0, 10)}
          />
          <YAxis tick={{ fontSize: 11, fill: "#6b7280" }} />
          <Tooltip
            contentStyle={{ fontSize: 12, borderRadius: "8px" }}
            formatter={(val: number) => val?.toFixed(2)}
          />
          <Legend wrapperStyle={{ fontSize: 12 }} />

          {/* CI band */}
          <Area
            dataKey="ci"
            stroke="none"
            fill="#a5b4fc"
            fillOpacity={0.3}
            name="95% CI"
            connectNulls
          />
          {/* Actual */}
          <Line
            dataKey="actual"
            stroke="#4f46e5"
            strokeWidth={2}
            dot={false}
            name="Actual"
            connectNulls
          />
          {/* Forecast */}
          <Line
            dataKey="forecast"
            stroke="#f59e0b"
            strokeWidth={2}
            strokeDasharray="5 3"
            dot={false}
            name="Forecast"
            connectNulls
          />
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}
