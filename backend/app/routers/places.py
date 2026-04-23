from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.db.session import get_db
from app.models import PlaceSample, User
from app.schemas import PlaceSamplesBatchIn

router = APIRouter(prefix="/places", tags=["places"])


@router.post("/samples:batch")
def upload_place_samples(
    batch: PlaceSamplesBatchIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    for s in batch.samples:
        db.add(PlaceSample(user_id=user.id, lat=s.lat, lon=s.lon, ts=s.ts))
    db.commit()
    return {"inserted": len(batch.samples)}

