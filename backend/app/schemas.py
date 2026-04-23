from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, Field


class UserOut(BaseModel):
    id: int
    email: str | None = None


class AuthGoogleIn(BaseModel):
    id_token: str = Field(min_length=10)
    device_label: str | None = Field(default=None, max_length=100)


class AuthOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class UsageEventIn(BaseModel):
    package_name: str
    start_ts: datetime
    end_ts: datetime
    duration_ms: int = Field(ge=0)


class UsageBatchIn(BaseModel):
    device_label: str | None = Field(default=None, max_length=100)
    events: list[UsageEventIn]


class UsageDailyOut(BaseModel):
    date: date
    package_name: str
    total_ms: int


class UsageSummaryOut(BaseModel):
    days: list[UsageDailyOut]


class PushTokenIn(BaseModel):
    fcm_token: str
    platform: str = Field(default="android", max_length=32)
    device_label: str | None = Field(default=None, max_length=100)


class PushTestIn(BaseModel):
    title: str = "Test"
    body: str = "Hello from MVP"


class ShareSettingsOut(BaseModel):
    parent_share_level: str
    org_share_level: str
    allow_app_names: bool


class ShareSettingsPatch(BaseModel):
    parent_share_level: str | None = None
    org_share_level: str | None = None
    allow_app_names: bool | None = None


class PlaceSampleIn(BaseModel):
    lat: float
    lon: float
    ts: datetime


class PlaceSamplesBatchIn(BaseModel):
    samples: list[PlaceSampleIn]


class OrgUsageTotalOut(BaseModel):
    date: date
    total_ms: int


class OrgUsageSummaryOut(BaseModel):
    days: list[OrgUsageTotalOut]

