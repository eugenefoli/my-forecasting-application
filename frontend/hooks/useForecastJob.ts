"use client";

import { useEffect, useRef, useState } from "react";
import { getForecastJob, type JobDetail } from "@/services/api";

const POLL_INTERVAL_MS = 2500;

export function useForecastJob(jobId: string | null) {
  const [job, setJob] = useState<JobDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    if (!jobId) return;

    const poll = async () => {
      try {
        const data = await getForecastJob(jobId);
        setJob(data);
        if (data.status === "done" || data.status === "failed") {
          if (timerRef.current) clearInterval(timerRef.current);
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : "Unknown error");
        if (timerRef.current) clearInterval(timerRef.current);
      }
    };

    poll();
    timerRef.current = setInterval(poll, POLL_INTERVAL_MS);
    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
    };
  }, [jobId]);

  return { job, error, isPolling: job?.status === "pending" || job?.status === "running" };
}
