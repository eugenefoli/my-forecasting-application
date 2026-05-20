const NEXT_PUBLIC_API_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

// ── Types ──────────────────────────────────────────────────────────────────

export interface UploadResponse {
  upload_id: string;
  filename: string;
  rows: number;
  columns: string[];
  dtypes: Record<string, string>;
  preview: Record<string, unknown>[];
}

export interface QualityReport {
  n_observations: number;
  missing_pct: number;
  n_duplicates: number;
  n_gaps: number;
  n_outliers: number;
  detected_frequency: string;
  frequency_name: string;
}

export interface ForecastRequest {
  job_id: string; // upload_id
  date_col: string;
  value_cols: string[];
  horizon: number;
  strategy: "expanding" | "walk_forward";
  n_windows: number;
  phase: "mvp" | "full";
  impute_strategy: "ffill" | "linear" | "zero";
}

export interface JobSummary {
  id: string;
  status: string;
  dataset_name: string | null;
  created_at: string;
}

export interface SeriesResult {
  series_id: string;
  status: "success" | "failed";
  best_model?: string;
  error?: string;
  cv_results?: {
    name: string;
    cv_metrics: { mae: number; rmse: number; mape: number } | null;
    error: string | null;
  }[];
  final_forecasts?: Record<
    string,
    { forecast: number[]; lower: number[]; upper: number[] }
  >;
  ensemble?: { forecast: number[]; lower: number[]; upper: number[] };
}

export interface JobDetail {
  id: string;
  status: string;
  dataset_name: string | null;
  result: SeriesResult[] | null;
  error: string | null;
  created_at: string;
  updated_at: string;
}

// ── API functions ────────────────────────────────────────────────────────────

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${NEXT_PUBLIC_API_URL}${path}`, init);
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`API ${path} → ${res.status}: ${text}`);
  }
  return res.json() as Promise<T>;
}

export async function uploadFile(file: File): Promise<UploadResponse> {
  const form = new FormData();
  form.append("file", file);
  return apiFetch<UploadResponse>("/data/upload", { method: "POST", body: form });
}

export async function getQualityReport(
  upload_id: string,
  date_col: string,
  value_col: string
): Promise<QualityReport> {
  return apiFetch<QualityReport>("/data/quality", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ upload_id, date_col, value_col }),
  });
}

export async function runForecast(
  req: ForecastRequest
): Promise<{ job_id: string; status: string }> {
  return apiFetch("/forecast/run", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
  });
}

export async function getForecastJob(job_id: string): Promise<JobDetail> {
  return apiFetch<JobDetail>(`/forecast/${job_id}`);
}

export async function listJobs(): Promise<JobSummary[]> {
  return apiFetch<JobSummary[]>("/jobs/");
}

export function getExportUrl(job_id: string): string {
  return `${NEXT_PUBLIC_API_URL}/jobs/${job_id}/export`;
}
