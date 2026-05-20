"""Data ingestion router: file upload and DB connection."""

from __future__ import annotations

import uuid
import json
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, HTTPException
from pydantic import BaseModel

from utils.preprocessing import read_file, data_quality_report, parse_datetime_column

router = APIRouter(prefix="/data", tags=["data"])

# In-memory dataset store keyed by upload_id (MVP-only; swap for DB in production)
_datasets: dict[str, dict] = {}


def get_dataset(upload_id: str) -> dict:
    if upload_id not in _datasets:
        raise HTTPException(status_code=404, detail=f"Dataset {upload_id!r} not found.")
    return _datasets[upload_id]


@router.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """Accept CSV or Excel upload, return column names + quality report."""
    if file.filename is None:
        raise HTTPException(400, "No filename provided.")

    content = await file.read()
    try:
        df = read_file(content, file.filename)
    except Exception as exc:
        raise HTTPException(400, f"Could not parse file: {exc}")

    upload_id = str(uuid.uuid4())
    _datasets[upload_id] = {"df": df, "filename": file.filename}

    return {
        "upload_id": upload_id,
        "filename": file.filename,
        "rows": len(df),
        "columns": df.columns.tolist(),
        "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
        "preview": df.head(5).to_dict(orient="records"),
    }


class QualityRequest(BaseModel):
    upload_id: str
    date_col: str
    value_col: str


@router.post("/quality")
def quality_report(req: QualityRequest):
    """Return a data quality report for the specified columns."""
    ds = get_dataset(req.upload_id)
    df = ds["df"]
    if req.date_col not in df.columns:
        raise HTTPException(400, f"date_col {req.date_col!r} not in dataset.")
    if req.value_col not in df.columns:
        raise HTTPException(400, f"value_col {req.value_col!r} not in dataset.")
    try:
        report = data_quality_report(df, req.date_col, req.value_col)
    except Exception as exc:
        raise HTTPException(422, str(exc))
    return report


class DBConnectRequest(BaseModel):
    db_type: str   # postgres | mysql | sqlite | snowflake | bigquery | redshift
    connection_string: str
    query: str


@router.post("/connect")
def connect_database(req: DBConnectRequest):
    """
    Connect to a SQL/cloud DB, run a query, and store the result as a dataset.
    Returns upload_id + preview (identical interface to /upload).
    """
    try:
        import pandas as pd
        from sqlalchemy import create_engine, text

        engine = create_engine(req.connection_string)
        with engine.connect() as conn:
            df = pd.read_sql(text(req.query), conn)
    except ImportError as e:
        raise HTTPException(501, f"Driver not installed: {e}")
    except Exception as exc:
        raise HTTPException(400, f"DB connection failed: {exc}")

    upload_id = str(uuid.uuid4())
    _datasets[upload_id] = {"df": df, "filename": f"{req.db_type}_query"}

    return {
        "upload_id": upload_id,
        "filename": f"{req.db_type}_query",
        "rows": len(df),
        "columns": df.columns.tolist(),
        "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
        "preview": df.head(5).to_dict(orient="records"),
    }
