from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import create_access_token
from app.db.session import get_db
from app.google_token import GoogleTokenError, verify_google_id_token
from app.models import Device, ShareSetting, User
from app.schemas import AuthGoogleIn, AuthOut, UserOut
from app.settings import settings

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/google", response_model=AuthOut)
async def auth_google(payload: AuthGoogleIn, db: Session = Depends(get_db)) -> AuthOut:
    try:
        claims = await verify_google_id_token(payload.id_token, expected_audience=settings.google_client_id)
    except GoogleTokenError as e:
        raise HTTPException(status_code=401, detail=str(e)) from e

    google_sub = claims["sub"]
    email = claims.get("email")

    user = db.query(User).filter(User.google_sub == google_sub).one_or_none()
    if user is None:
        user = User(google_sub=google_sub, email=email)
        db.add(user)
        db.flush()
        db.add(ShareSetting(user_id=user.id))  # defaults: private

    if payload.device_label:
        existing = (
            db.query(Device)
            .filter(Device.user_id == user.id, Device.device_label == payload.device_label)
            .one_or_none()
        )
        if existing is None:
            db.add(Device(user_id=user.id, device_label=payload.device_label))

    db.commit()

    token = create_access_token(user_id=user.id)
    return AuthOut(access_token=token, user=UserOut(id=user.id, email=user.email))

