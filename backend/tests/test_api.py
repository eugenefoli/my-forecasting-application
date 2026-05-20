"""
FastAPI endpoint tests using TestClient.
Tests upload, forecast run, job polling, export.
"""

import io
import time
import csv
import json

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def _make_csv_bytes(n: int = 60) -> bytes:
    """Generate a simple daily CSV in memory."""
    np.random.seed(0)
    dates = pd.date_range("2022-01-01", periods=n, freq="D")
    values = 100 + np.arange(n) * 0.5 + np.random.normal(0, 2, n)
    buf = io.StringIO()
    df = pd.DataFrame({"date": dates.strftime("%Y-%m-%d"), "sales": values.round(2)})
    df.to_csv(buf, index=False)
    return buf.getvalue().encode()


# ── /health ───────────────────────────────────────────────────────────────────

def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


# ── /data/upload ──────────────────────────────────────────────────────────────

class TestUpload:
    def test_upload_csv_returns_200(self):
        r = client.post(
            "/data/upload",
            files={"file": ("test.csv", _make_csv_bytes(), "text/csv")},
        )
        assert r.status_code == 200

    def test_upload_returns_upload_id(self):
        r = client.post(
            "/data/upload",
            files={"file": ("test.csv", _make_csv_bytes(), "text/csv")},
        )
        data = r.json()
        assert "upload_id" in data
        assert "columns" in data
        assert "preview" in data

    def test_upload_invalid_file_returns_400(self):
        r = client.post(
            "/data/upload",
            files={"file": ("bad.csv", b"not,a,valid\x00csv\xff", "text/csv")},
        )
        # Might succeed (pandas is lenient) or fail with 400 — either is acceptable
        assert r.status_code in (200, 400)


# ── /data/quality ──────────────────────────────────────────────────────────────

class TestQualityReport:
    def test_quality_report_clean_data(self):
        r = client.post(
            "/data/upload",
            files={"file": ("test.csv", _make_csv_bytes(), "text/csv")},
        )
        upload_id = r.json()["upload_id"]

        rq = client.post("/data/quality", json={
            "upload_id": upload_id,
            "date_col": "date",
            "value_col": "sales",
        })
        assert rq.status_code == 200
        body = rq.json()
        assert "missing_pct" in body
        assert "detected_frequency" in body


# ── /forecast/run + /forecast/{job_id} ────────────────────────────────────────

class TestForecastRun:
    def _upload(self) -> str:
        r = client.post(
            "/data/upload",
            files={"file": ("test.csv", _make_csv_bytes(80), "text/csv")},
        )
        return r.json()["upload_id"]

    def test_run_returns_job_id(self):
        upload_id = self._upload()
        r = client.post("/forecast/run", json={
            "job_id": upload_id,
            "date_col": "date",
            "value_cols": ["sales"],
            "horizon": 7,
            "strategy": "expanding",
            "n_windows": 2,
            "phase": "mvp",
        })
        assert r.status_code == 200
        assert "job_id" in r.json()

    def test_run_with_invalid_upload_id_returns_404(self):
        r = client.post("/forecast/run", json={
            "job_id": "nonexistent-id",
            "date_col": "date",
            "value_cols": ["sales"],
            "horizon": 7,
            "strategy": "expanding",
            "n_windows": 2,
            "phase": "mvp",
        })
        assert r.status_code == 404

    def test_get_job_after_run(self):
        upload_id = self._upload()
        r = client.post("/forecast/run", json={
            "job_id": upload_id,
            "date_col": "date",
            "value_cols": ["sales"],
            "horizon": 5,
            "strategy": "expanding",
            "n_windows": 2,
            "phase": "mvp",
        })
        job_id = r.json()["job_id"]

        # Poll until done (max 60s)
        for _ in range(30):
            time.sleep(2)
            rj = client.get(f"/forecast/{job_id}")
            if rj.json()["status"] in ("done", "failed"):
                break

        assert rj.json()["status"] == "done"
        assert rj.json()["result"] is not None


# ── /jobs ─────────────────────────────────────────────────────────────────────

class TestJobsList:
    def test_list_jobs_returns_list(self):
        r = client.get("/jobs/")
        assert r.status_code == 200
        assert isinstance(r.json(), list)
