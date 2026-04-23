from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.db.session import get_db
from app.models import Device, UsageDaily, UsageEvent, User
from app.schemas import UsageBatchIn, UsageDailyOut, UsageSummaryOut

router = APIRouter(prefix="/usage", tags=["usage"])


def _ensure_device(db: Session, *, user_id: int, device_label: str | None) -> Device | None:
    if not device_label:
        return None
    device = db.query(Device).filter(Device.user_id == user_id, Device.device_label == device_label).one_or_none()
    if device is None:
        device = Device(user_id=user_id, device_label=device_label)
        db.add(device)
        db.flush()
    return device


@router.post("/events:batch")
def upload_usage_batch(
    batch: UsageBatchIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    device = _ensure_device(db, user_id=user.id, device_label=batch.device_label)

    for ev in batch.events:
        db.add(
            UsageEvent(
                user_id=user.id,
                device_id=device.id if device else None,
                package_name=ev.package_name,
                start_ts=ev.start_ts,
                end_ts=ev.end_ts,
                duration_ms=ev.duration_ms,
            )
        )

        day = ev.start_ts.date()
        existing = (
            db.query(UsageDaily)
            .filter(UsageDaily.user_id == user.id, UsageDaily.date == day, UsageDaily.package_name == ev.package_name)
            .one_or_none()
        )
        if existing is None:
            db.add(UsageDaily(user_id=user.id, date=day, package_name=ev.package_name, total_ms=ev.duration_ms))
        else:
            existing.total_ms += ev.duration_ms

    db.commit()
    return {"inserted": len(batch.events)}


@router.get("/summary", response_model=UsageSummaryOut)
def usage_summary(
    range: str = Query(default="7d", pattern="^(7d|30d)$"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UsageSummaryOut:
    days = 7 if range == "7d" else 30
    start_day = date.today() - timedelta(days=days - 1)

    rows = (
        db.query(UsageDaily.date, UsageDaily.package_name, UsageDaily.total_ms)
        .filter(UsageDaily.user_id == user.id, UsageDaily.date >= start_day)
        .order_by(UsageDaily.date.asc(), UsageDaily.total_ms.desc())
        .all()
    )

    out = [UsageDailyOut(date=r[0], package_name=r[1], total_ms=r[2]) for r in rows]
    return UsageSummaryOut(days=out)

