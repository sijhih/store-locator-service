from fastapi import FastAPI

from app.database import create_db_and_tables
from app.routers import auth, stores_admin, stores_public, users_admin

from fastapi import Depends

from app.models import User
from app.permissions import require_permission

app = FastAPI(
    title="Store Locator Service",
    version="1.0.0",
)


@app.on_event("startup")
def on_startup():
    create_db_and_tables()


app.include_router(auth.router)
app.include_router(stores_admin.router)
app.include_router(stores_public.router)
app.include_router(users_admin.router)

@app.get("/")
def root():
    return {"message": "Store Locator Service is running"}


@app.get("/health")
def health_check():
    return {"status": "ok"}

# test
@app.get("/api/test/protected")
def protected_test(
    current_user: User = Depends(require_permission("store:read")),
):
    return {
        "message": "You have store:read permission",
        "user_id": current_user.user_id,
        "email": current_user.email,
    }


@app.get("/api/test/admin-only")
def admin_only_test(
    current_user: User = Depends(require_permission("user:create")),
):
    return {
        "message": "You have user:create permission",
        "user_id": current_user.user_id,
        "email": current_user.email,
    }