from pydantic import BaseModel, Field
from typing import Any, Literal


class ForecastRequest(BaseModel):
    job_id: str
    date_col: str
    value_cols: list[str]
    horizon: int = Field(default=12, ge=1, le=365)
    strategy: Literal["expanding", "walk_forward"] = "expanding"
    n_windows: int = Field(default=3, ge=1, le=20)
    phase: Literal["mvp", "full"] = "full"
    impute_strategy: Literal["ffill", "linear", "zero"] = "linear"


class JobStatusResponse(BaseModel):
    id: str
    status: str
    dataset_name: str | None
    result: Any | None
    error: str | None
    created_at: str
    updated_at: str
