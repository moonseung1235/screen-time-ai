from __future__ import annotations

import base64
import json

import firebase_admin
from firebase_admin import credentials, messaging

from app.settings import settings


def init_firebase() -> None:
    if firebase_admin._apps:  # type: ignore[attr-defined]
        return
    if not settings.fcm_service_account_json_b64:
        return
    raw = base64.b64decode(settings.fcm_service_account_json_b64).decode("utf-8")
    cred_dict = json.loads(raw)
    cred = credentials.Certificate(cred_dict)
    firebase_admin.initialize_app(cred)


def send_push(*, token: str, title: str, body: str, data: dict[str, str] | None = None) -> str:
    init_firebase()
    if not firebase_admin._apps:  # type: ignore[attr-defined]
        raise RuntimeError("FCM not configured (FCM_SERVICE_ACCOUNT_JSON_B64 missing)")
    message = messaging.Message(
        token=token,
        notification=messaging.Notification(title=title, body=body),
        data=data or {},
    )
    return messaging.send(message)

