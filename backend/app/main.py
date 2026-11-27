import os
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import engine, Base
import app.models  # ensure models are registered
from app.routers import (
    auth, tables, qr, categories, menu, orders,
    kitchen, waiter, billing, inventory, coupons,
    reviews, analytics, settings as settings_router,
    restaurants, ws, reservations
)

# Initialize Database Schema
Base.metadata.create_all(bind=engine)

# Ensure legacy SQLite/MySQL schemas have newer columns
try:
    from sqlalchemy import inspect, text
    inspector = inspect(engine)
    table_names = set(inspector.get_table_names())
    with engine.begin() as conn:
        if "table_sessions" in table_names:
            existing_cols = {col["name"] for col in inspector.get_columns("table_sessions")}
            if "customer_name" not in existing_cols:
                conn.execute(text("ALTER TABLE table_sessions ADD COLUMN customer_name VARCHAR(100) NULL"))
            if "customer_phone" not in existing_cols:
                conn.execute(text("ALTER TABLE table_sessions ADD COLUMN customer_phone VARCHAR(30) NULL"))
            if "customer_email" not in existing_cols:
                conn.execute(text("ALTER TABLE table_sessions ADD COLUMN customer_email VARCHAR(100) NULL"))
        if "orders" in table_names:
            order_cols = {col["name"] for col in inspector.get_columns("orders")}
            if "customer_email" not in order_cols:
                conn.execute(text("ALTER TABLE orders ADD COLUMN customer_email VARCHAR(100) NULL"))
except Exception as _mig_err:
    pass

# Auto-seed essential defaults if new database is detected, and ensure popular dishes exist
try:
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from app.database import SessionLocal
    from app.models.user import User
    from seed import seed_database, ensure_popular_dishes
    with SessionLocal() as _db:
        if _db.query(User).count() == 0:
            seed_database()
        else:
            ensure_popular_dishes(_db)
except Exception as _e:
    pass

app = FastAPI(
    title="SmartDine API",
    description="Complete QR-Based Restaurant Ordering & Management System",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API Routers
app.include_router(auth.router)
app.include_router(tables.router)
app.include_router(qr.router)
app.include_router(categories.router)
app.include_router(menu.router)
app.include_router(orders.router)
app.include_router(kitchen.router)
app.include_router(waiter.router)
app.include_router(billing.router)
app.include_router(inventory.router)
app.include_router(coupons.router)
app.include_router(reviews.router)
app.include_router(analytics.router)
app.include_router(settings_router.router)
app.include_router(restaurants.router)
app.include_router(reservations.router)
app.include_router(ws.router)

# Health check
@app.get("/api/health", tags=["System"])
def health_check():
    return {
        "status": "healthy",
        "service": "SmartDine API",
        "environment": settings.ENVIRONMENT,
        "database": str(engine.url)
    }

# Dynamic route for QR URL: /menu/{token}
@app.get("/menu/{token}", response_class=RedirectResponse)
def menu_token_redirect(token: str):
    return RedirectResponse(url=f"/customer/menu.html?token={token}")

# Static Directories Paths
BACKEND_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BACKEND_DIR.parent / "frontend"

# Mount Media & Generated QR Directories
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")
app.mount("/generated_qr", StaticFiles(directory=settings.QR_DIR), name="generated_qr")

# Mount Frontend Directories
if FRONTEND_DIR.exists():
    app.mount("/customer", StaticFiles(directory=str(FRONTEND_DIR / "customer")), name="frontend_customer")
    app.mount("/admin", StaticFiles(directory=str(FRONTEND_DIR / "admin")), name="frontend_admin")
    app.mount("/kitchen", StaticFiles(directory=str(FRONTEND_DIR / "kitchen")), name="frontend_kitchen")
    app.mount("/waiter", StaticFiles(directory=str(FRONTEND_DIR / "waiter")), name="frontend_waiter")
    app.mount("/auth", StaticFiles(directory=str(FRONTEND_DIR / "auth")), name="frontend_auth")
    app.mount("/css", StaticFiles(directory=str(FRONTEND_DIR / "css")), name="frontend_css")
    app.mount("/js", StaticFiles(directory=str(FRONTEND_DIR / "js")), name="frontend_js")
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIR / "assets")), name="frontend_assets")

    @app.get("/", response_class=FileResponse)
    def serve_root():
        return FileResponse(str(FRONTEND_DIR / "index.html"))
