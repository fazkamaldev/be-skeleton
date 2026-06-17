from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class SiteSettingCreate(BaseModel):
    site_key: str = Field(min_length=1, max_length=255)
    site_value: str = Field(min_length=1)


class SiteSettingUpdate(BaseModel):
    site_key: str = Field(min_length=1, max_length=255)
    site_value: str = Field(min_length=1)


class SiteSettingPatch(BaseModel):
    site_key: str | None = Field(default=None, min_length=1, max_length=255)
    site_value: str | None = Field(default=None, min_length=1)


class SiteSettingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    site_key: str
    site_value: str
    created_at: datetime
