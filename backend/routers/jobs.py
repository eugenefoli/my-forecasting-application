"""Jobs list + export router."""

from __future__ import annotations

import csv
import io

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from database import get_db, ForecastJob

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("/")
def list_jobs(db: Session = Depends(get_db)):
    jobs = db.query(ForecastJob).order_by(ForecastJob.created_at.desc()).limit(50).all()
    return [
        {
            "id": j.id,
            "status": j.status,
            "dataset_name": j.dataset_name,
            "created_at": j.created_at.isoformat(),
        }
        for j in jobs
    ]


@router.get("/{job_id}/export")
def export_job(job_id: str, db: Session = Depends(get_db)):
    """Download forecast results as CSV."""
    job = db.query(ForecastJob).filter(ForecastJob.id == job_id).first()
    if not job:
        raise HTTPException(404, f"Job {job_id!r} not found.")
    if job.status != "done":
        raise HTTPException(400, f"Job is not done yet (status: {job.status}).")

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["series_id", "step", "forecast", "lower", "upper", "model"])

    for series_result in job.result or []:
        sid = series_result.get("series_id", "")
        best = series_result.get("best_model", "")
        final = series_result.get("final_forecasts", {})
        model_fc = final.get(best, {})
        forecasts = model_fc.get("forecast", [])
        lowers = model_fc.get("lower", forecasts)
        uppers = model_fc.get("upper", forecasts)
        for i, (fc, lo, hi) in enumerate(zip(forecasts, lowers, uppers), start=1):
            writer.writerow([sid, i, round(fc, 4), round(lo, 4), round(hi, 4), best])

    output.seek(0)
    return StreamingResponse(
        output,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="forecast_{job_id}.csv"'},
    )
