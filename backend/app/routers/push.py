from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.db.session import get_db
from app.fcm import send_push
from app.models import Device, PushToken, User
from app.schemas import PushTestIn, PushTokenIn

router = APIRouter(prefix="/push", tags=["push"])


def _ensure_device(db: Session, *, user_id: int, device_label: str | None) -> Device | None:
    if not device_label:
        return None
    device = db.query(Device).filter(Device.user_id == user_id, Device.device_label == device_label).one_or_none()
    if device is None:
        device = Device(user_id=user_id, device_label=device_label)
        db.add(device)
        db.flush()
    return device


@router.post("/token")
def register_token(
    payload: PushTokenIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    device = _ensure_device(db, user_id=user.id, device_label=payload.device_label)

    existing = db.query(PushToken).filter(PushToken.user_id == user.id, PushToken.fcm_token == payload.fcm_token).one_or_none()
    if existing is None:
        db.add(
            PushToken(
                user_id=user.id,
                device_id=device.id if device else None,
                fcm_token=payload.fcm_token,
                platform=payload.platform,
            )
        )
        db.commit()
        return {"registered": True}

    existing.platform = payload.platform
    existing.device_id = device.id if device else existing.device_id
    db.commit()
    return {"registered": False}


@router.post("/test")
def test_push(
    payload: PushTestIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    token = db.query(PushToken).filter(PushToken.user_id == user.id).order_by(PushToken.created_at.desc()).first()
    if token is None:
        raise HTTPException(status_code=400, detail="No push token registered")

    msg_id = send_push(token=token.fcm_token, title=payload.title, body=payload.body, data={"kind": "test"})
    return {"message_id": msg_id}

