"""Forecast execution router."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

import numpy as np
import pandas as pd
from fastapi import APIRouter, BackgroundTasks, HTTPException, Depends
from sqlalchemy.orm import Session

from database import get_db, ForecastJob
from schemas import ForecastRequest
from routers.data import get_dataset
from utils.preprocessing import prepare_series
from forecaster import run_all_series

router = APIRouter(prefix="/forecast", tags=["forecast"])


def _run_job(job_id: str, req: ForecastRequest) -> None:
    """Background task: load data, run models, persist results."""
    from database import SessionLocal
    db = SessionLocal()
    try:
        job = db.query(ForecastJob).filter(ForecastJob.id == job_id).first()
        job.status = "running"
        db.commit()

        ds_store = get_dataset(req.job_id)  # req.job_id holds the upload_id
        df = ds_store["df"]

        series_map: dict[str, dict] = {}
        detected_freq = None

        for col in req.value_cols:
            try:
                dates, values, freq = prepare_series(
                    df, req.date_col, col, req.impute_strategy
                )
                if detected_freq is None:
                    detected_freq = freq
                series_map[col] = {"y": values.to_numpy(dtype=float), "ds": dates}
            except ValueError as exc:
                series_map[col] = {"error": str(exc)}

        valid_series = {k: v for k, v in series_map.items() if "error" not in v}
        errored_series = {k: v["error"] for k, v in series_map.items() if "error" in v}

        all_results = []
        if valid_series:
            all_results = run_all_series(
                valid_series,
                h=req.horizon,
                freq=detected_freq or "D",
                strategy=req.strategy,
                n_windows=req.n_windows,
                phase=req.phase,
            )

        for col, err in errored_series.items():
            all_results.append({"series_id": col, "status": "failed", "error": err})

        job.result = all_results
        job.status = "done"
        db.commit()
    except Exception as exc:
        job = db.query(ForecastJob).filter(ForecastJob.id == job_id).first()
        if job:
            job.status = "failed"
            job.error = str(exc)
            db.commit()
    finally:
        db.close()


@router.post("/run")
def run_forecast(
    req: ForecastRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """Submit a forecast job. Returns job_id immediately; processing is async."""
    # Validate upload exists
    ds_store = get_dataset(req.job_id)

    job_id = str(uuid.uuid4())
    job = ForecastJob(
        id=job_id,
        status="pending",
        dataset_name=ds_store.get("filename"),
        config=req.model_dump(),
    )
    db.add(job)
    db.commit()

    background_tasks.add_task(_run_job, job_id, req)
    return {"job_id": job_id, "status": "pending"}


@router.get("/{job_id}")
def get_forecast(job_id: str, db: Session = Depends(get_db)):
    """Poll job status and retrieve results when done."""
    job = db.query(ForecastJob).filter(ForecastJob.id == job_id).first()
    if not job:
        raise HTTPException(404, f"Job {job_id!r} not found.")
    return {
        "id": job.id,
        "status": job.status,
        "dataset_name": job.dataset_name,
        "result": job.result,
        "error": job.error,
        "created_at": job.created_at.isoformat(),
        "updated_at": job.updated_at.isoformat(),
    }
