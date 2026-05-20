/**
 * Tests for api.ts service layer using fetch mocks.
 */

import { uploadFile, listJobs, runForecast, getForecastJob } from "@/services/api";

const mockFetch = jest.fn();
global.fetch = mockFetch;

function mockOk(data: unknown) {
  mockFetch.mockResolvedValueOnce({
    ok: true,
    json: async () => data,
  });
}

function mockError(status: number, text: string) {
  mockFetch.mockResolvedValueOnce({
    ok: false,
    status,
    text: async () => text,
  });
}

beforeEach(() => mockFetch.mockClear());

describe("uploadFile", () => {
  it("calls POST /data/upload and returns upload response", async () => {
    const payload = {
      upload_id: "abc-123",
      filename: "test.csv",
      rows: 100,
      columns: ["date", "sales"],
      dtypes: { date: "object", sales: "float64" },
      preview: [],
    };
    mockOk(payload);
    const file = new File(["date,sales\n2023-01-01,10"], "test.csv", { type: "text/csv" });
    const result = await uploadFile(file);
    expect(result.upload_id).toBe("abc-123");
    expect(mockFetch).toHaveBeenCalledWith(
      expect.stringContaining("/data/upload"),
      expect.objectContaining({ method: "POST" })
    );
  });

  it("throws on non-OK response", async () => {
    mockError(400, "Bad request");
    const file = new File([""], "bad.csv");
    await expect(uploadFile(file)).rejects.toThrow("400");
  });
});

describe("listJobs", () => {
  it("returns array of jobs", async () => {
    mockOk([{ id: "j1", status: "done", dataset_name: "test", created_at: "2024-01-01" }]);
    const jobs = await listJobs();
    expect(Array.isArray(jobs)).toBe(true);
    expect(jobs[0].id).toBe("j1");
  });
});

describe("runForecast", () => {
  it("posts forecast request and returns job_id", async () => {
    mockOk({ job_id: "job-xyz", status: "pending" });
    const result = await runForecast({
      job_id: "upload-123",
      date_col: "date",
      value_cols: ["sales"],
      horizon: 12,
      strategy: "expanding",
      n_windows: 3,
      phase: "full",
      impute_strategy: "linear",
    });
    expect(result.job_id).toBe("job-xyz");
  });
});

describe("getForecastJob", () => {
  it("fetches job detail by id", async () => {
    mockOk({ id: "j1", status: "done", result: [], error: null, created_at: "2024-01-01", updated_at: "2024-01-01", dataset_name: "test" });
    const job = await getForecastJob("j1");
    expect(job.status).toBe("done");
  });
});
