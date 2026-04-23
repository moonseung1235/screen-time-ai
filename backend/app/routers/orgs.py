from __future__ import annotations

from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.db.session import get_db
from app.models import OrgMembership, ShareLevel, ShareSetting, UsageDaily, User
from app.schemas import OrgUsageSummaryOut, OrgUsageTotalOut

router = APIRouter(prefix="/orgs", tags=["orgs"])


@router.get("/{org_id}/usage/summary", response_model=OrgUsageSummaryOut)
def org_usage_summary(
    org_id: int,
    range: str = Query(default="7d", pattern="^(7d|30d)$"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrgUsageSummaryOut:
    # 최소 권한: org 멤버만 접근 가능
    membership = (
        db.query(OrgMembership)
        .filter(OrgMembership.org_id == org_id, OrgMembership.user_id == user.id)
        .one_or_none()
    )
    if membership is None:
        raise HTTPException(status_code=403, detail="Not a member of org")

    days = 7 if range == "7d" else 30
    start_day = date.today() - timedelta(days=days - 1)

    # org_share_level != none 인 사용자만, 앱명/개인식별 없이 총량만 집계
    member_user_ids = [r[0] for r in db.query(OrgMembership.user_id).filter(OrgMembership.org_id == org_id).all()]
    if not member_user_ids:
        return OrgUsageSummaryOut(days=[])

    allowed_user_ids = [
        r[0]
        for r in db.query(ShareSetting.user_id)
        .filter(ShareSetting.user_id.in_(member_user_ids), ShareSetting.org_share_level != ShareLevel.none)
        .all()
    ]
    if not allowed_user_ids:
        return OrgUsageSummaryOut(days=[])

    rows = (
        db.query(UsageDaily.date, func.coalesce(func.sum(UsageDaily.total_ms), 0))
        .filter(UsageDaily.user_id.in_(allowed_user_ids), UsageDaily.date >= start_day)
        .group_by(UsageDaily.date)
        .order_by(UsageDaily.date.asc())
        .all()
    )

    return OrgUsageSummaryOut(days=[OrgUsageTotalOut(date=r[0], total_ms=int(r[1])) for r in rows])

