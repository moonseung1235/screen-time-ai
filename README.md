# AI 스크린타임 MVP (e2e)

Flutter(Android) + FastAPI + PostgreSQL + Redis + FCM + (Ollama/Prophet/KMeans) 를 로컬에서 한 번에 구동하는 MVP입니다.

## 폴더 구조

- `infra/`: 로컬 인프라 (docker-compose, env 템플릿)
- `backend/`: FastAPI 서버 + 워커
- `mobile/`: Flutter Android 앱

## 사전 준비

- Docker Desktop
- Python 3.11+
- (모바일) Flutter 최신 stable + Android Studio

## 로컬 실행(백엔드)

1) 환경변수 준비

```bash
copy infra\.env.example infra\.env
copy backend\.env.example backend\.env
```

2) Postgres/Redis/Backend 기동

```bash
docker compose -f infra\docker-compose.yml --env-file infra\.env up -d --build
```

3) DB 마이그레이션

```bash
docker compose -f infra\docker-compose.yml exec backend alembic upgrade head
```

4) API 확인

- Swagger: `http://localhost:8000/docs`

## 워커 실행(변화감지/규칙평가/장소클러스터)

```bash
docker compose -f infra\docker-compose.yml exec backend python -m app.worker
```

## 모바일 실행(요약)

`mobile/` 폴더에서 Flutter로 실행합니다.
- Google Sign-In용 Android 설정(`google-services.json`, SHA-1 등)은 `mobile/README.md`를 참고하세요.

## 주의(프라이버시)

이 MVP는 화면 내용/메시지 본문 등 민감 정보는 수집하지 않고, 앱 패키지명과 사용 시간(집계용)만 저장합니다.

