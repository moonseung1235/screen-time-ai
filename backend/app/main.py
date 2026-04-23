from __future__ import annotations

from fastapi import FastAPI

from app.routers import auth, orgs, places, push, share, usage


def create_app() -> FastAPI:
    app = FastAPI(title="AI Screentime MVP API", version="0.1.0")
    app.include_router(auth.router)
    app.include_router(usage.router)
    app.include_router(push.router)
    app.include_router(share.router)
    app.include_router(places.router)
    app.include_router(orgs.router)
    return app

