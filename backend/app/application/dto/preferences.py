from pydantic import BaseModel, ConfigDict, model_validator

from app.domain.enums import MapStyle


class PreferenceResponse(BaseModel):
    dark_mode: bool
    default_map_style: MapStyle | None
    notifications_enabled: bool


class PreferenceUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dark_mode: bool | None = None
    default_map_style: MapStyle | None = None
    notifications_enabled: bool | None = None

    @model_validator(mode="after")
    def require_change(self) -> "PreferenceUpdateRequest":
        if not self.model_fields_set:
            raise ValueError("At least one preference must be supplied.")
        return self
