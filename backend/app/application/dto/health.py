"""DTOs for operational health checks."""

from typing import Literal

from pydantic import BaseModel, ConfigDict


class HealthResponse(BaseModel):
    """Response returned when the API process is healthy."""

    model_config = ConfigDict(frozen=True)

    status: Literal["ok"] = "ok"
