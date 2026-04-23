from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.db.session import get_db
from app.models import ShareLevel, ShareSetting, User
from app.schemas import ShareSettingsOut, ShareSettingsPatch

router = APIRouter(prefix="/share", tags=["share"])


@router.get("/settings", response_model=ShareSettingsOut)
def get_settings(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ShareSettingsOut:
    row = db.query(ShareSetting).filter(ShareSetting.user_id == user.id).one_or_none()
    if row is None:
        row = ShareSetting(user_id=user.id)
        db.add(row)
        db.commit()
        db.refresh(row)
    return ShareSettingsOut(
        parent_share_level=row.parent_share_level.value,
        org_share_level=row.org_share_level.value,
        allow_app_names=row.allow_app_names,
    )


@router.patch("/settings", response_model=ShareSettingsOut)
def patch_settings(
    payload: ShareSettingsPatch,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ShareSettingsOut:
    row = db.query(ShareSetting).filter(ShareSetting.user_id == user.id).one_or_none()
    if row is None:
        row = ShareSetting(user_id=user.id)
        db.add(row)
        db.flush()

    def _parse_level(v: str | None) -> ShareLevel | None:
        if v is None:
            return None
        try:
            return ShareLevel(v)
        except Exception as e:  # noqa: BLE001
            raise HTTPException(status_code=400, detail=f"Invalid share level: {v}") from e

    if payload.parent_share_level is not None:
        row.parent_share_level = _parse_level(payload.parent_share_level)  # type: ignore[assignment]
    if payload.org_share_level is not None:
        row.org_share_level = _parse_level(payload.org_share_level)  # type: ignore[assignment]
    if payload.allow_app_names is not None:
        row.allow_app_names = payload.allow_app_names

    db.commit()
    return ShareSettingsOut(
        parent_share_level=row.parent_share_level.value,
        org_share_level=row.org_share_level.value,
        allow_app_names=row.allow_app_names,
    )

