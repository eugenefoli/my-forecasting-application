/**
 * Tests for useForecastJob polling hook.
 */

import { renderHook, waitFor, act } from "@testing-library/react";
import { useForecastJob } from "@/hooks/useForecastJob";
import * as api from "@/services/api";

jest.mock("@/services/api");
const mockGetForecastJob = api.getForecastJob as jest.MockedFunction<typeof api.getForecastJob>;

const pendingJob = {
  id: "j1", status: "pending", result: null, error: null,
  dataset_name: "test", created_at: "2024-01-01", updated_at: "2024-01-01",
};
const doneJob = { ...pendingJob, status: "done", result: [] };

beforeEach(() => {
  jest.useFakeTimers();
  mockGetForecastJob.mockClear();
});

afterEach(() => {
  jest.useRealTimers();
});

describe("useForecastJob", () => {
  it("returns null job when jobId is null", () => {
    const { result } = renderHook(() => useForecastJob(null));
    expect(result.current.job).toBeNull();
    expect(result.current.isPolling).toBe(false);
  });

  it("fetches job on mount", async () => {
    mockGetForecastJob.mockResolvedValue(doneJob);
    const { result } = renderHook(() => useForecastJob("j1"));
    await waitFor(() => expect(result.current.job?.id).toBe("j1"));
  });

  it("isPolling is true when job is pending", async () => {
    mockGetForecastJob.mockResolvedValue(pendingJob);
    const { result } = renderHook(() => useForecastJob("j1"));
    await waitFor(() => expect(result.current.job).not.toBeNull());
    expect(result.current.isPolling).toBe(true);
  });

  it("stops polling when job is done", async () => {
    mockGetForecastJob
      .mockResolvedValueOnce(pendingJob)
      .mockResolvedValueOnce(doneJob);

    const { result } = renderHook(() => useForecastJob("j1"));
    await waitFor(() => expect(result.current.job?.status).toBe("pending"));
    act(() => { jest.advanceTimersByTime(3000); });
    await waitFor(() => expect(result.current.job?.status).toBe("done"));
    expect(result.current.isPolling).toBe(false);
  });

  it("sets error on fetch failure", async () => {
    mockGetForecastJob.mockRejectedValue(new Error("Network error"));
    const { result } = renderHook(() => useForecastJob("j1"));
    await waitFor(() => expect(result.current.error).toBe("Network error"));
  });
});
