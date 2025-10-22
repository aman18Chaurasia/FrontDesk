from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
import threading
import time

from .db import Base, engine, SessionLocal
from .routes.api import router as api_router
from .routes.admin import router as admin_router
from .services.help_requests import HelpRequestService
from .settings import HELP_REQUEST_TIMEOUT_MINUTES


def create_app() -> FastAPI:
    Base.metadata.create_all(bind=engine)

    app = FastAPI(title="Frontdesk Human-in-the-Loop")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_router)
    app.include_router(admin_router)
    app.mount("/static", StaticFiles(directory="app/static"), name="static")

    @app.on_event("startup")
    def start_background_worker():
        def sweeper():
            while True:
                try:
                    db: Session = SessionLocal()
                    svc = HelpRequestService(db)
                    count = svc.mark_unresolved_older_than(HELP_REQUEST_TIMEOUT_MINUTES)
                    if count:
                        print(f"[sweeper] Marked {count} pending requests as unresolved (timeout)")
                except Exception as e:
                    print(f"[sweeper:error] {e}")
                finally:
                    try:
                        db.close()
                    except Exception:
                        pass
                time.sleep(60)  # run every minute

        t = threading.Thread(target=sweeper, daemon=True)
        t.start()

    return app


app = create_app()
