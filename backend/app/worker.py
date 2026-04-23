from __future__ import annotations

from datetime import datetime, timedelta, timezone

from arq import cron
from arq.connections import RedisSettings
from arq.worker import run_worker
from sqlalchemy import func

from app.db.session import SessionLocal
from app.fcm import send_push
from app.models import (
    NotificationJob,
    NotificationJobStatus,
    PointsLedger,
    PlaceCluster,
    PlaceSample,
    PushToken,
    Rule,
    RuleConstraint,
    RuleStatus,
    UsageDaily,
)
from app.settings import settings


def _utc_now() -> datetime:
    return datetime.now(tz=timezone.utc)


def _has_fcm() -> bool:
    return bool(settings.fcm_service_account_json_b64)


async def process_notification_jobs(ctx) -> None:
    if not _has_fcm():
        return

    now = _utc_now()
    with SessionLocal() as db:
        jobs = (
            db.query(NotificationJob)
            .filter(NotificationJob.status == NotificationJobStatus.pending, NotificationJob.next_run_at <= now)
            .order_by(NotificationJob.next_run_at.asc())
            .limit(50)
            .all()
        )
        if not jobs:
            return

        for job in jobs:
            job.status = NotificationJobStatus.running
        db.commit()

        for job in jobs:
            try:
                token = (
                    db.query(PushToken)
                    .filter(PushToken.user_id == job.user_id)
                    .order_by(PushToken.created_at.desc())
                    .first()
                )
                if token is None:
                    job.status = NotificationJobStatus.failed
                    job.payload = {**job.payload, "error": "no_push_token"}
                    db.commit()
                    continue

                title = str(job.payload.get("title") or "알림")
                body = str(job.payload.get("body") or "")
                data = job.payload.get("data") if isinstance(job.payload.get("data"), dict) else None
                send_push(token=token.fcm_token, title=title, body=body, data={k: str(v) for k, v in (data or {}).items()})
                job.status = NotificationJobStatus.completed
            except Exception as e:  # noqa: BLE001
                job.status = NotificationJobStatus.failed
                job.payload = {**job.payload, "error": str(e)}
            db.commit()


async def forecast_usage_changes(ctx) -> None:
    # MVP: Prophet 없이도 동작하는 변화 감지(주간 평균 비교)
    if not _has_fcm():
        return

    today = _utc_now().date()
    end = today - timedelta(days=1)
    start = end - timedelta(days=13)
    split = end - timedelta(days=6)

    with SessionLocal() as db:
        rows = (
            db.query(UsageDaily.user_id, UsageDaily.package_name, UsageDaily.date, UsageDaily.total_ms)
            .filter(UsageDaily.date >= start, UsageDaily.date <= end)
            .all()
        )
        if not rows:
            return

        # group by (user, package)
        buckets: dict[tuple[int, str], list[tuple[datetime, int]]] = {}
        for user_id, pkg, day, total in rows:
            buckets.setdefault((user_id, pkg), []).append((day, total))

        for (user_id, pkg), points in buckets.items():
            prev = [ms for (d, ms) in points if d < split]
            curr = [ms for (d, ms) in points if d >= split]
            if len(prev) < 3 or len(curr) < 3:
                continue
            prev_avg = sum(prev) / len(prev)
            curr_avg = sum(curr) / len(curr)
            diff = curr_avg - prev_avg
            if diff >= 10 * 60 * 1000:  # +10분 이상 증가
                db.add(
                    NotificationJob(
                        user_id=user_id,
                        type="usage_increase",
                        payload={
                            "title": "사용 시간이 늘었어요",
                            "body": f"{pkg} 사용 시간이 지난주보다 약 {int(diff/60000)}분 증가했어요.",
                            "data": {"package_name": pkg, "diff_minutes": int(diff / 60000)},
                        },
                        next_run_at=_utc_now(),
                    )
                )
        db.commit()


async def evaluate_rules(ctx) -> None:
    # MVP: rule_constraints(type=total_limit/app_limit)만 평가
    today = _utc_now().date()
    target_day = today - timedelta(days=1)

    with SessionLocal() as db:
        rules = db.query(Rule).filter(Rule.status == RuleStatus.active).all()
        if not rules:
            return

        for rule in rules:
            constraints = db.query(RuleConstraint).filter(RuleConstraint.rule_id == rule.id).all()
            if not constraints:
                continue

            for c in constraints:
                if c.type == "total_limit":
                    limit_ms = int(c.payload.get("limit_ms") or 0)
                    if limit_ms <= 0:
                        continue
                    total = (
                        db.query(func.coalesce(func.sum(UsageDaily.total_ms), 0))
                        .filter(UsageDaily.user_id == rule.user_id, UsageDaily.date == target_day)
                        .scalar()
                    )
                    if total <= limit_ms:
                        db.add(
                            PointsLedger(
                                user_id=rule.user_id,
                                delta=10,
                                reason="rule_total_limit_met",
                                ref_type="rule",
                                ref_id=str(rule.id),
                            )
                        )
                elif c.type == "app_limit":
                    pkg = str(c.payload.get("package_name") or "")
                    limit_ms = int(c.payload.get("limit_ms") or 0)
                    if not pkg or limit_ms <= 0:
                        continue
                    total = (
                        db.query(func.coalesce(func.sum(UsageDaily.total_ms), 0))
                        .filter(UsageDaily.user_id == rule.user_id, UsageDaily.date == target_day, UsageDaily.package_name == pkg)
                        .scalar()
                    )
                    if total <= limit_ms:
                        db.add(
                            PointsLedger(
                                user_id=rule.user_id,
                                delta=5,
                                reason="rule_app_limit_met",
                                ref_type="rule",
                                ref_id=str(rule.id),
                            )
                        )
        db.commit()


async def cluster_places(ctx) -> None:
    # MVP: 최근 위치 샘플을 K-Means로 군집화 (옵트인/샘플 데이터용)
    try:
        from sklearn.cluster import KMeans  # type: ignore
    except Exception:  # noqa: BLE001
        return

    with SessionLocal() as db:
        # 최근 7일 위치 샘플이 충분한 사용자만
        cutoff = _utc_now() - timedelta(days=7)
        user_ids = [r[0] for r in db.query(PlaceSample.user_id).filter(PlaceSample.ts >= cutoff).distinct().all()]
        for user_id in user_ids:
            samples = (
                db.query(PlaceSample.lat, PlaceSample.lon)
                .filter(PlaceSample.user_id == user_id, PlaceSample.ts >= cutoff)
                .limit(5000)
                .all()
            )
            if len(samples) < 30:
                continue

            X = [[float(lat), float(lon)] for (lat, lon) in samples]
            k = 3 if len(X) >= 90 else 2
            model = KMeans(n_clusters=k, n_init="auto", random_state=42)
            model.fit(X)

            # 기존 클러스터는 덮어쓰기(MVP 단순화)
            db.query(PlaceCluster).filter(PlaceCluster.user_id == user_id).delete()
            for idx, (cent_lat, cent_lon) in enumerate(model.cluster_centers_):
                db.add(
                    PlaceCluster(
                        user_id=user_id,
                        cluster_id=int(idx),
                        centroid_lat=float(cent_lat),
                        centroid_lon=float(cent_lon),
                        label=None,
                    )
                )
        db.commit()


class WorkerSettings:
    redis_settings = RedisSettings.from_dsn(settings.redis_url)

    cron_jobs = [
        cron(process_notification_jobs, minute={*range(0, 60, 1)}),
        cron(forecast_usage_changes, minute={0, 30}),
        cron(evaluate_rules, minute={15, 45}),
        cron(cluster_places, hour={3}, minute={0}),
    ]


def main() -> None:
    run_worker(WorkerSettings)


if __name__ == "__main__":
    main()

